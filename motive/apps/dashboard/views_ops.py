from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Max, Q, Sum
from django.forms import inlineformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import CustomerNote, CustomerTag, User
from apps.catalog.models import Product, ProductReview, ProductVariant
from apps.commerce.models import Order
from apps.content.media import create_image_asset
from apps.content.models import MediaAsset
from apps.core import audit
from apps.core import permissions as rbac
from apps.core.csvutil import csv_response
from apps.core.models import AuditLog, BusinessSettings
from apps.core.permissions import has_perm
from apps.gallery.models import Project, ProjectImage
from apps.inventory import services as inventory
from apps.inventory.models import StockMovement
from apps.notifications import emails
from apps.notifications.models import EmailLog
from apps.services import quotes as quote_service
from apps.services.models import Enquiry, Quote, QuoteItem

from .access import require, staff_required
from .forms import StyledMixin, build_form_class


# ------------------------------------------------------------------ inventory
@staff_required("inventory.view")
def inventory_list(request):
    qs = ProductVariant.objects.select_related("product").filter(product__track_inventory=True).exclude(
        product__status=Product.ARCHIVED)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(sku__icontains=q) | Q(product__name__icontains=q) | Q(name__icontains=q))
    state = request.GET.get("state")
    if state == "low":
        qs = qs.filter(stock_on_hand__lte=F("stock_reserved") + F("low_stock_threshold"),
                       stock_on_hand__gt=F("stock_reserved"))
    elif state == "out":
        qs = qs.filter(stock_on_hand__lte=F("stock_reserved"))
    elif state == "reserved":
        qs = qs.filter(stock_reserved__gt=0)
    if request.GET.get("export") == "csv":
        return csv_response("motive-inventory.csv", ["SKU", "Product", "Option", "On hand", "Reserved", "Available",
                                                     "Low-stock threshold", "Backorder"],
                            ([v.sku, v.product.name, v.name, v.stock_on_hand, v.stock_reserved, v.available,
                              v.low_stock_threshold, "yes" if v.allow_backorder else "no"] for v in qs))
    page = Paginator(qs.order_by("product__name", "sort_order"), 60).get_page(request.GET.get("page"))
    return render(request, "dashboard/inventory.html", {
        "nav_key": "inventory", "page": page, "q": q, "reasons": StockMovement.REASONS,
        "can_adjust": has_perm(request.user, "inventory.adjust"),
        "movements": StockMovement.objects.select_related("variant__product", "actor", "order")[:30],
    })


@require_POST
@staff_required("inventory.adjust")
def inventory_adjust(request, pk):
    v = get_object_or_404(ProductVariant, pk=pk)
    mode = request.POST.get("mode", "delta")
    reason = request.POST.get("reason") or StockMovement.ADJUSTMENT
    if reason not in dict(StockMovement.REASONS) or reason in (StockMovement.SALE, StockMovement.RESERVE,
                                                               StockMovement.RELEASE):
        reason = StockMovement.ADJUSTMENT
    note = request.POST.get("note", "").strip()[:200]
    try:
        qty = int(request.POST.get("qty", ""))
        if mode == "set":
            inventory.adjust_stock(v.pk, set_to=qty, reason=reason, note=note, actor=request.user)
        else:
            inventory.adjust_stock(v.pk, delta=qty, reason=reason, note=note, actor=request.user)
    except (TypeError, ValueError) as e:
        messages.error(request, str(e) if "below zero" in str(e) else "Enter a whole number.")
    else:
        v.refresh_from_db()
        audit.log("inventory.adjust", request=request, target=v, summary=f"{v.sku} stock → {v.stock_on_hand}",
                  data={"mode": mode, "qty": request.POST.get("qty"), "reason": reason, "note": note})
        messages.success(request, f"{v.sku}: {v.stock_on_hand} on hand, {v.available} available.")
    return redirect(request.POST.get("next") or "dashboard:inventory")


# ------------------------------------------------------------------ customers
@staff_required("customers.view")
def customers(request):
    qs = User.objects.filter(role=rbac.CUSTOMER).annotate(
        n_orders=Count("orders", filter=Q(orders__payment_status__in=["paid", "partially_refunded"])),
        spent=Sum("orders__total", filter=Q(orders__payment_status__in=["paid", "partially_refunded"])),
        last_order=Max("orders__placed_at"))
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) |
                       Q(phone__icontains=q))
    if request.GET.get("tag"):
        qs = qs.filter(tags__id=request.GET["tag"])
    if request.GET.get("marketing") == "1":
        qs = qs.filter(marketing_consent=True)
    if request.GET.get("export") == "csv":
        require(request, "customers.edit")
        audit.log("customers.export", request=request, summary=f"Exported {qs.count()} customers")
        return csv_response("motive-customers.csv", ["Email", "First name", "Last name", "Phone", "Paid orders",
                                                     "Total spent", "Marketing consent", "Joined"],
                            ([u.email, u.first_name, u.last_name, u.phone, u.n_orders, u.spent or 0,
                              "yes" if u.marketing_consent else "no", u.date_joined.date()] for u in qs))
    page = Paginator(qs.order_by("-date_joined"), 50).get_page(request.GET.get("page"))
    return render(request, "dashboard/customers.html", {"nav_key": "customers", "page": page, "q": q,
                                                        "tags": CustomerTag.objects.all()})


@staff_required("customers.view")
def customer_detail(request, pk):
    customer = get_object_or_404(User.objects.prefetch_related("tags", "addresses", "vehicles__make",
                                                               "vehicles__model"), pk=pk)
    if customer.is_staff_member and not has_perm(request.user, "staff.manage"):
        raise PermissionDenied
    if request.method == "POST":
        require(request, "customers.edit")
        if request.POST.get("note"):
            CustomerNote.objects.create(customer=customer, author=request.user, body=request.POST["note"][:4000])
            audit.log("customer.note", request=request, target=customer, summary=f"Note on {customer.email}")
            messages.success(request, "Note added.")
        if "tags" in request.POST:
            customer.tags.set(CustomerTag.objects.filter(pk__in=request.POST.getlist("tags")))
            messages.success(request, "Tags updated.")
        return redirect("dashboard:customer", pk=pk)
    orders = Order.objects.filter(Q(user=customer) | Q(email__iexact=customer.email, user__isnull=True)) \
        .exclude(payment_status=Order.PAY_EXPIRED).order_by("-placed_at")
    paid = orders.filter(payment_status__in=[Order.PAY_PAID, Order.PAY_PARTIAL])
    return render(request, "dashboard/customer_detail.html", {
        "nav_key": "customers", "customer": customer, "orders": orders[:50],
        "lifetime": paid.aggregate(s=Sum("total"))["s"] or 0, "paid_count": paid.count(),
        "enquiries": Enquiry.objects.filter(Q(user=customer) | Q(email__iexact=customer.email))[:20],
        "quotes": Quote.objects.filter(Q(user=customer) | Q(customer_email__iexact=customer.email))[:20],
        "notes": customer.staff_notes.select_related("author"), "all_tags": CustomerTag.objects.all(),
        "wishlist": customer.wishlist.select_related("product")[:20],
        "can_edit": has_perm(request.user, "customers.edit"),
    })


# ------------------------------------------------------------------ enquiries & quotes
class EnquiryUpdateForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Enquiry
        fields = ["status", "assigned_to", "scheduled_for", "internal_notes"]
        widgets = {"scheduled_for": forms.DateTimeInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()
        self.fields["assigned_to"].queryset = User.objects.filter(role__in=rbac.STAFF_ROLES, is_active=True)


@staff_required("quotes.view")
def enquiries(request):
    qs = Enquiry.objects.select_related("assigned_to", "service").annotate(n_files=Count("attachments"))
    status = request.GET.get("status")
    view = request.GET.get("view", "board" if not status else "list")
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(reference__icontains=q) |
                       Q(vehicle_make__icontains=q) | Q(vehicle_model__icontains=q))
    if request.GET.get("kind"):
        qs = qs.filter(kind=request.GET["kind"])
    if request.GET.get("mine"):
        qs = qs.filter(assigned_to=request.user)
    ctx = {"nav_key": "enquiries", "q": q, "kinds": Enquiry.KINDS, "statuses": Enquiry.STATUSES, "view": view}
    if view == "board":
        cols = []
        for code, label in Enquiry.STATUSES:
            if code == Enquiry.CLOSED:
                continue
            items = list(qs.filter(status=code).order_by("-created_at")[:25])
            cols.append({"code": code, "label": label, "items": items,
                         "count": qs.filter(status=code).count()})
        ctx["columns"] = cols
    else:
        if status:
            qs = qs.filter(status=status)
        ctx["page"] = Paginator(qs.order_by("-created_at"), 50).get_page(request.GET.get("page"))
    return render(request, "dashboard/enquiries.html", ctx)


@staff_required("quotes.view")
def enquiry_detail(request, pk):
    enquiry = get_object_or_404(Enquiry.objects.select_related("service", "product", "assigned_to", "user")
                                .prefetch_related("attachments", "quotes"), pk=pk)
    form = EnquiryUpdateForm(request.POST or None, instance=enquiry)
    if request.method == "POST":
        require(request, "quotes.edit")
        if form.is_valid():
            old_status = Enquiry.objects.get(pk=pk).status
            form.save()
            audit.log("enquiry.update", request=request, target=enquiry,
                      summary=f"{enquiry.reference}: {old_status} → {enquiry.status}", data={"changed": form.changed_data})
            if (enquiry.status == Enquiry.SCHEDULED and old_status != Enquiry.SCHEDULED and enquiry.scheduled_for
                    and request.POST.get("notify")):
                log = emails.appointment_confirmed(enquiry)
                messages.info(request, f"Appointment email: {log.get_status_display().lower()}.")
            messages.success(request, "Enquiry updated.")
            return redirect("dashboard:enquiry", pk=pk)
    return render(request, "dashboard/enquiry_detail.html", {
        "nav_key": "enquiries", "enquiry": enquiry, "form": form, "can_edit": has_perm(request.user, "quotes.edit"),
        "email_log": EmailLog.objects.filter(related_type="Enquiry", related_id=str(enquiry.pk))[:10],
    })


@staff_required("quotes.view")
def enquiry_attachment(request, pk):
    from django.http import FileResponse, Http404

    from apps.services.models import EnquiryAttachment

    att = get_object_or_404(EnquiryAttachment, pk=pk)
    try:
        fh = att.file.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404
    resp = FileResponse(fh, content_type="image/webp")
    resp["Cache-Control"] = "private, no-store"
    resp["X-Content-Type-Options"] = "nosniff"
    return resp


@require_POST
@staff_required("quotes.edit")
def enquiry_quote(request, pk):
    enquiry = get_object_or_404(Enquiry, pk=pk)
    q = quote_service.quote_from_enquiry(enquiry, actor=request.user)
    if enquiry.status in (Enquiry.NEW, Enquiry.CONTACTED, Enquiry.REVIEW):
        enquiry.status = Enquiry.PREPARED
        enquiry.save(update_fields=["status", "updated_at"])
    audit.log("quote.create", request=request, target=q, summary=f"Quote {q.number} from {enquiry.reference}")
    return redirect("dashboard:quote", pk=q.pk)


class QuoteForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Quote
        fields = ["customer_name", "customer_email", "customer_phone", "vehicle", "valid_until", "deposit_amount",
                  "deposit_payment_url", "customer_notes", "internal_notes"]
        widgets = {"valid_until": forms.DateInput()}
        help_texts = {"deposit_payment_url": "Optional. Paste a Stripe Payment Link created in your Stripe Dashboard."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()

    def clean_deposit_payment_url(self):
        url = self.cleaned_data.get("deposit_payment_url", "")
        if url and not url.startswith("https://"):
            raise ValidationError("Payment links must start with https://")
        return url


QuoteItemFormSet = inlineformset_factory(Quote, QuoteItem, fields=["kind", "description", "quantity", "unit_price",
                                                                   "sort_order"], extra=2, can_delete=True)


@staff_required("quotes.view")
def quotes(request):
    qs = Quote.objects.select_related("enquiry").order_by("-created_at")
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(customer_name__icontains=q) | Q(customer_email__icontains=q))
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    return render(request, "dashboard/quotes.html", {"nav_key": "quotes", "page": page, "statuses": Quote.STATUSES,
                                                     "q": q})


@staff_required("quotes.view")
def quote_detail(request, pk=None):
    quote = get_object_or_404(Quote.objects.select_related("enquiry", "converted_order"), pk=pk) if pk else Quote()
    editable = quote.status in (Quote.DRAFT, "") or not quote.pk
    action = request.POST.get("action", "save") if request.method == "POST" else None
    data = request.POST if action in ("save", "send") else None
    form = QuoteForm(data, instance=quote)
    items = QuoteItemFormSet(data, instance=quote, prefix="items")
    if request.method == "POST":
        require(request, "quotes.edit")
        if action in ("save", "send") and editable:
            if form.is_valid() and items.is_valid():
                with transaction.atomic():
                    obj = form.save(commit=False)
                    if not obj.created_by_id:
                        obj.created_by = request.user
                    obj.save()
                    items.instance = obj
                    items.save()
                    obj.recalculate()
                    audit.log("quote.save", request=request, target=obj, summary=f"Saved {obj.number}")
                if action == "send":
                    try:
                        quote_service.send_quote(obj, actor=request.user, request=request)
                    except ValueError as e:
                        messages.error(request, str(e))
                        return redirect("dashboard:quote", pk=obj.pk)
                    messages.success(request, f"Quote {obj.number} sent. Check 'Emails sent' for the delivery hand-off.")
                else:
                    messages.success(request, "Quote saved as draft.")
                return redirect("dashboard:quote", pk=obj.pk)
            messages.error(request, "Please fix the highlighted fields.")
        elif action == "convert" and quote.pk:
            try:
                order = quote_service.convert_to_order(quote, actor=request.user, request=request)
            except ValueError as e:
                messages.error(request, str(e))
            else:
                messages.success(request, f"Created unpaid order {order.number}. Send the customer the order link so "
                                          "they can pay securely online.")
                return redirect("dashboard:order", pk=order.pk)
        elif action == "reopen" and quote.pk and quote.status in (Quote.SENT, Quote.DECLINED, Quote.EXPIRED):
            quote.status = Quote.DRAFT
            quote.save(update_fields=["status", "updated_at"])
            audit.log("quote.reopen", request=request, target=quote, summary=f"Reopened {quote.number}")
            messages.success(request, "Quote reopened as a draft. Send it again after editing.")
            return redirect("dashboard:quote", pk=quote.pk)
        elif action == "mark_accepted" and quote.pk and quote.status == Quote.SENT:
            quote_service.respond_to_quote(quote, accepted=True, request=request)
            audit.log("quote.accepted_by_staff", request=request, target=quote,
                      summary=f"Marked {quote.number} accepted on the customer's behalf")
            messages.success(request, "Marked as accepted.")
            return redirect("dashboard:quote", pk=quote.pk)
    return render(request, "dashboard/quote_detail.html", {
        "nav_key": "quotes", "quote": quote, "form": form, "items": items, "editable": editable,
        "can_edit": has_perm(request.user, "quotes.edit"), "site_url": settings.SITE_URL,
        "email_log": EmailLog.objects.filter(related_type="Quote", related_id=str(quote.pk))[:10] if quote.pk else [],
    })


# ------------------------------------------------------------------ gallery projects
ProjectForm = build_form_class(Project, exclude=["created_at", "updated_at"], folder="gallery",
                               widgets={"products": forms.SelectMultiple(attrs={"size": 8}),
                                        "services": forms.CheckboxSelectMultiple})
ProjectImageFormSet = inlineformset_factory(Project, ProjectImage, fields=["kind", "sort_order"], extra=0,
                                            can_delete=True)


@staff_required("gallery.edit")
def projects(request):
    qs = Project.objects.prefetch_related("images__asset").order_by("-created_at")
    return render(request, "dashboard/projects.html", {"nav_key": "projects", "projects": qs})


@staff_required("gallery.edit")
def project_edit(request, pk=None):
    project = get_object_or_404(Project, pk=pk) if pk else Project()
    form = ProjectForm(request.POST or None, request.FILES or None, instance=project)
    images = ProjectImageFormSet(request.POST or None, instance=project, prefix="img",
                                 queryset=ProjectImage.objects.select_related("asset"))
    if request.method == "POST":
        if form.is_valid() and images.is_valid():
            try:
                with transaction.atomic():
                    obj = form.save(commit=False)
                    form.save_media_uploads(obj, request.user)
                    obj.save()
                    form.save_m2m()
                    images.instance = obj
                    images.save()
                    for kind in (ProjectImage.BEFORE, ProjectImage.AFTER, ProjectImage.GALLERY):
                        for i, f in enumerate(request.FILES.getlist(f"upload_{kind}")[:20]):
                            asset = create_image_asset(f, user=request.user, folder="gallery",
                                                       alt_text=f"{obj.vehicle_name} — {kind}")
                            ProjectImage.objects.create(project=obj, asset=asset, kind=kind, sort_order=100 + i)
                    audit.log("project.save", request=request, target=obj, summary=f"Saved build {obj.title}")
            except ValidationError as e:
                messages.error(request, " ".join(e.messages))
            else:
                messages.success(request, "Build saved.")
                return redirect("dashboard:project_edit", pk=obj.pk)
        else:
            messages.error(request, "Please fix the highlighted fields.")
    return render(request, "dashboard/project_edit.html", {"nav_key": "projects", "form": form, "images": images,
                                                           "project": project})


# ------------------------------------------------------------------ media library
class MediaEditForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = MediaAsset
        fields = ["title", "alt_text", "caption", "credit", "folder"]


@staff_required("media.edit")
def media(request):
    if request.method == "POST":
        files = request.FILES.getlist("files")[:30]
        folder = request.POST.get("folder", "")[:60]
        ok, failed = 0, []
        for f in files:
            try:
                create_image_asset(f, user=request.user, folder=folder)
                ok += 1
            except ValidationError as e:
                failed.append(f"{f.name}: {' '.join(e.messages)}")
        video = request.POST.get("video_url", "").strip()
        if video:
            if video.startswith("https://"):
                MediaAsset.objects.create(kind=MediaAsset.VIDEO, video_url=video, folder=folder,
                                          title=request.POST.get("video_title", "")[:160], uploaded_by=request.user)
                ok += 1
            else:
                failed.append("Video links must start with https://")
        if ok:
            audit.log("media.upload", request=request, summary=f"Uploaded {ok} media item(s)")
            messages.success(request, f"{ok} item{'s' if ok != 1 else ''} added.")
        for msg in failed:
            messages.error(request, msg)
        return redirect("dashboard:media")
    qs = MediaAsset.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(alt_text__icontains=q) | Q(original_filename__icontains=q))
    if request.GET.get("folder"):
        qs = qs.filter(folder=request.GET["folder"])
    if request.GET.get("missing_alt"):
        qs = qs.filter(kind=MediaAsset.IMAGE, alt_text="")
    page = Paginator(qs, 48).get_page(request.GET.get("page"))
    folders = MediaAsset.objects.exclude(folder="").values_list("folder", flat=True).distinct().order_by("folder")
    return render(request, "dashboard/media.html", {"nav_key": "media", "page": page, "q": q, "folders": folders})


@staff_required("media.edit")
def media_detail(request, pk):
    asset = get_object_or_404(MediaAsset, pk=pk)
    refs = asset.references()
    form = MediaEditForm(request.POST or None, instance=asset)
    if request.method == "POST":
        if request.POST.get("action") == "delete":
            if refs:
                messages.error(request, "This file is still used and can't be deleted. Remove it from the items "
                                        "listed below first.")
            else:
                name = str(asset)
                for f in (asset.file, asset.web_file, asset.thumb_file):
                    if f:
                        f.delete(save=False)
                asset.delete()
                audit.log("media.delete", request=request, summary=f"Deleted media {name}")
                messages.success(request, "Media deleted.")
                return redirect("dashboard:media")
        elif form.is_valid():
            form.save()
            messages.success(request, "Details saved.")
            return redirect("dashboard:media_detail", pk=pk)
    return render(request, "dashboard/media_detail.html", {"nav_key": "media", "asset": asset, "refs": refs,
                                                           "form": form})


# ------------------------------------------------------------------ staff
class StaffForm(StyledMixin, forms.ModelForm):
    role = forms.ChoiceField(choices=[(r, l) for r, l in rbac.ROLE_CHOICES if r != rbac.CUSTOMER])

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "phone", "role", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()


@staff_required("staff.manage")
def staff(request):
    members = User.objects.filter(role__in=rbac.STAFF_ROLES).order_by("role", "email")
    return render(request, "dashboard/staff.html", {
        "nav_key": "staff", "members": members, "roles": rbac.ROLE_CHOICES,
        "matrix": [(code, label, [code in rbac.ROLE_PERMISSIONS.get(r, set()) for r, _ in rbac.ROLE_CHOICES[1:]])
                   for code, label in rbac.PERMISSIONS.items()],
        "role_labels": [l for r, l in rbac.ROLE_CHOICES[1:]],
    })


@staff_required("staff.manage")
def staff_edit(request, pk=None):
    member = get_object_or_404(User, pk=pk) if pk else None
    # is_valid() copies POST data onto the instance, so the guards below must use the stored values.
    old_role = member.role if member else None
    form = StaffForm(request.POST or None, instance=member)
    if request.method == "POST" and form.is_valid():
        new_role = form.cleaned_data["role"]
        if request.user.role != rbac.OWNER and (new_role == rbac.OWNER or old_role == rbac.OWNER):
            messages.error(request, "Only an owner can grant or change the Owner role.")
        elif member and member.pk == request.user.pk and (new_role != old_role or not form.cleaned_data["is_active"]):
            messages.error(request, "You can't change your own role or deactivate yourself.")
        elif old_role == rbac.OWNER and (new_role != rbac.OWNER or not form.cleaned_data["is_active"]) and \
                User.objects.filter(role=rbac.OWNER, is_active=True).exclude(pk=member.pk).count() < 1:
            messages.error(request, "There must always be at least one active owner.")
        else:
            with transaction.atomic():
                u = form.save(commit=False)
                created = u.pk is None
                if created:
                    u.set_unusable_password()
                u.is_staff = False
                u.save()
                if request.POST.get("reset_mfa") and not created and u.pk != request.user.pk:
                    u.mfa_enabled, u.mfa_secret = False, ""
                    u.save(update_fields=["mfa_enabled", "mfa_secret"])
                    u.recovery_codes.all().delete()
                    audit.log("staff.mfa_reset", request=request, target=u, summary=f"Reset MFA for {u.email}")
                audit.log("staff.create" if created else "staff.update", request=request, target=u,
                          summary=f"{u.email} role={u.role} active={u.is_active}")
            if created:
                log = _send_set_password(u)
                messages.success(request, f"Staff account created. Set-password email to {u.email}: "
                                          f"{log.get_status_display().lower()}.")
            else:
                messages.success(request, "Staff member updated.")
                if request.POST.get("resend_invite"):
                    log = _send_set_password(u)
                    messages.info(request, f"Set-password email: {log.get_status_display().lower()}.")
            return redirect("dashboard:staff")
    return render(request, "dashboard/staff_edit.html", {"nav_key": "staff", "form": form, "member": member})


def _send_set_password(user):
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return emails.send("password_reset", user.email, "Set up your Motive Customs staff account",
                       {"reset_path": f"/account/reset/{uid}/{token}/", "user": user, "new_staff": True}, user)


# ------------------------------------------------------------------ settings
SettingsForm = build_form_class(BusinessSettings, exclude=["updated_at"])


@staff_required("settings.edit")
def business_settings(request):
    obj = BusinessSettings.objects.get(pk=BusinessSettings.load().pk)
    original = BusinessSettings.objects.get(pk=obj.pk)
    form = SettingsForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        before = {f: getattr(original, f) for f in form.changed_data}
        form.save()
        audit.log("settings.update", request=request, target=obj, summary="Business settings updated",
                  data={"changed": {k: [str(v), str(form.cleaned_data.get(k))] for k, v in before.items()}})
        messages.success(request, "Settings saved.")
        return redirect("dashboard:settings")
    return render(request, "dashboard/settings.html", {
        "nav_key": "settings", "form": form, "stripe_mode": _stripe_mode(), "email_backend": settings.EMAIL_BACKEND,
        "environment": settings.ENVIRONMENT,
    })


def _stripe_mode():
    key = settings.STRIPE_SECRET_KEY or ""
    if not key:
        return "Not configured"
    if key.startswith(("sk_test_", "rk_test_")):
        return "Test mode"
    return "Live mode" if key.startswith(("sk_live_", "rk_live_")) else "Unknown key type"


@staff_required("products.view")
def reviews(request):
    qs = ProductReview.objects.select_related("product", "user").order_by("-created_at")
    status = request.GET.get("status") or ProductReview.PENDING
    if status != "all":
        qs = qs.filter(status=status)
    if request.method == "POST":
        require(request, "products.edit")
        review = get_object_or_404(ProductReview, pk=request.POST.get("id"))
        decision = request.POST.get("decision")
        if decision in (ProductReview.PUBLISHED, ProductReview.REJECTED):
            review.status = decision
            review.moderated_by = request.user
            review.moderated_at = timezone.now()
            review.save(update_fields=["status", "moderated_by", "moderated_at", "updated_at"])
            audit.log("review.moderate", request=request, target=review,
                      summary=f"{decision} review of {review.product} by {review.user.email}")
            messages.success(request, "Review updated.")
        return redirect(request.get_full_path())
    return render(request, "dashboard/reviews.html", {
        "nav_key": "reviews", "reviews": qs[:100], "status": status,
        "can_edit": has_perm(request.user, "products.edit"),
    })


# ------------------------------------------------------------------ audit & emails
@staff_required("audit.view")
def audit_log(request):
    qs = AuditLog.objects.select_related("actor")
    if request.GET.get("q"):
        q = request.GET["q"]
        qs = qs.filter(Q(action__icontains=q) | Q(summary__icontains=q) | Q(actor__email__icontains=q))
    page = Paginator(qs, 100).get_page(request.GET.get("page"))
    return render(request, "dashboard/audit.html", {"nav_key": "audit", "page": page})


@staff_required("settings.edit")
def email_log(request):
    qs = EmailLog.objects.all()
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    page = Paginator(qs, 100).get_page(request.GET.get("page"))
    return render(request, "dashboard/emails.html", {"nav_key": "emails", "page": page,
                                                     "statuses": EmailLog.STATUS, "backend": settings.EMAIL_BACKEND})

