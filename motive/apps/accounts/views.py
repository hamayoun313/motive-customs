import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.catalog.models import Product
from apps.commerce import cart as cart_service
from apps.commerce.models import Order
from apps.core import audit, ratelimit
from apps.core.permissions import STAFF_ROLES
from apps.notifications import emails
from apps.services.models import Enquiry, Quote

from . import mfa, recovery
from .forms import (AddressForm, LoggedPasswordResetForm, LoginForm, MFACodeForm, ProfileForm, RegisterForm,
                    VehicleForm)
from .models import Address, EmailToken, SavedVehicle, User, WishlistItem

MFA_SESSION = "mfa_pending"
MFA_PENDING_SECONDS = 300


def _safe_next(request, default):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                               require_https=request.is_secure()):
        return nxt
    return default


def _default_landing(user):
    return reverse("dashboard:home") if user.is_staff_member else reverse("accounts:overview")


def _complete_login(request, user, nxt=None):
    cart_token = request.session.get(cart_service.SESSION_KEY)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    cart_service.merge_on_login(request, user, cart_token)
    if user.is_staff_member:
        audit.log("auth.login", request=request, actor=user, target=user, summary="Staff sign-in")
    return redirect(nxt or _default_landing(user))


# ------------------------------------------------------------------ sign in / out
def login_view(request):
    if request.user.is_authenticated:
        return redirect(_safe_next(request, _default_landing(request.user)))
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        ip_ok = ratelimit.request_allowed(request, "login-ip", 30, 900)
        email_ok = ratelimit.hit("login-email", email, 10, 900)
        if not (ip_ok and email_ok):
            messages.error(request, "Too many sign-in attempts. Please wait 15 minutes or reset your password.")
        else:
            user = authenticate(request, username=email, password=form.cleaned_data["password"])
            if user is None:
                form.add_error(None, "That email and password don't match an account.")
                if User.objects.filter(email__iexact=email, role__in=STAFF_ROLES).exists():
                    audit.log("auth.failed", request=request, summary=f"Failed staff sign-in for {email}")
            elif user.mfa_enabled:
                request.session[MFA_SESSION] = {"uid": user.pk, "ts": time.time(),
                                                "next": _safe_next(request, "")}
                return redirect("accounts:mfa_verify")
            else:
                ratelimit.reset("login-email", email)
                return _complete_login(request, user, _safe_next(request, ""))
    return render(request, "accounts/login.html", {"form": form, "next": _safe_next(request, "")})


def mfa_verify(request):
    pending = request.session.get(MFA_SESSION)
    if not pending or time.time() - pending.get("ts", 0) > MFA_PENDING_SECONDS:
        request.session.pop(MFA_SESSION, None)
        messages.info(request, "Please sign in again.")
        return redirect("accounts:login")
    user = User.objects.filter(pk=pending["uid"], is_active=True).first()
    if user is None:
        raise Http404
    form = MFACodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not ratelimit.hit("mfa", user.pk, 8, 900):
            messages.error(request, "Too many attempts. Please wait 15 minutes.")
        elif mfa.verify(user.mfa_secret, form.cleaned_data["code"], user.pk):
            request.session.pop(MFA_SESSION, None)
            ratelimit.reset("login-email", user.email)
            return _complete_login(request, user, pending.get("next") or None)
        elif recovery.consume(user, form.cleaned_data["code"]):
            request.session.pop(MFA_SESSION, None)
            ratelimit.reset("login-email", user.email)
            audit.log("auth.recovery_used", request=request, actor=user, target=user,
                      summary="Signed in with a recovery code")
            messages.warning(request, "You signed in with a recovery code. That code is now used up — "
                                      "generate new ones from Security if you're running low.")
            return _complete_login(request, user, pending.get("next") or None)
        else:
            form.add_error("code", "That code isn't valid. Use your authenticator app, or a recovery code.")
            audit.log("auth.mfa_failed", request=request, actor=user, target=user, summary="Invalid MFA code")
    return render(request, "accounts/mfa_verify.html", {"form": form})


@require_POST
def logout_view(request):
    if request.user.is_authenticated and request.user.is_staff_member:
        audit.log("auth.logout", request=request, summary="Staff sign-out")
    logout(request)
    messages.success(request, "You've been signed out.")
    return redirect("storefront:home")


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:overview")
    form = RegisterForm(request.POST or None)
    if request.method == "POST":
        if not ratelimit.request_allowed(request, "register", 10, 3600):
            messages.error(request, "Too many sign-ups from your connection. Please try again later.")
        elif form.is_valid():
            with transaction.atomic():
                user = form.save()
                token = EmailToken.objects.create(user=user, purpose="verify")
            emails.welcome(user, reverse("accounts:verify_email", args=[token.token]))
            messages.success(request, "Welcome! Your account is ready.")
            return _complete_login(request, user, _safe_next(request, ""))
    return render(request, "accounts/register.html", {"form": form, "next": _safe_next(request, "")})


def verify_email(request, token):
    t = EmailToken.objects.select_related("user").filter(token=token, purpose="verify", used_at__isnull=True).first()
    if t is None or (timezone.now() - t.created_at).days > 7:
        messages.error(request, "That verification link is invalid or has expired.")
        return redirect("storefront:home")
    t.used_at = timezone.now()
    t.save(update_fields=["used_at"])
    t.user.email_verified = True
    t.user.save(update_fields=["email_verified"])
    messages.success(request, "Thanks — your email address is confirmed.")
    return redirect("accounts:overview" if request.user.is_authenticated else "accounts:login")


class PasswordResetView(auth_views.PasswordResetView):
    template_name = "accounts/password_reset.html"
    form_class = LoggedPasswordResetForm
    success_url = reverse_lazy("accounts:password_reset_done")

    def post(self, request, *args, **kwargs):
        if not ratelimit.request_allowed(request, "pw-reset", 5, 3600):
            messages.error(request, "Too many reset requests. Please try again later.")
            return redirect("accounts:password_reset")
        return super().post(request, *args, **kwargs)


class PasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class PasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"


# ------------------------------------------------------------------ account area
@login_required
def overview(request):
    u = request.user
    return render(request, "accounts/overview.html", {
        "orders": Order.objects.filter(user=u).exclude(status=Order.CANCELLED, payment_status=Order.PAY_EXPIRED)[:3],
        "vehicles": u.vehicles.select_related("make", "model", "generation")[:3],
        "wishlist_count": u.wishlist.count(),
        "open_quotes": Quote.objects.filter(user=u, status=Quote.SENT).count(),
        "section": "overview",
    })


@login_required
def orders(request):
    qs = Order.objects.filter(user=request.user).exclude(payment_status=Order.PAY_EXPIRED,
                                                         status=Order.CANCELLED)
    return render(request, "accounts/orders.html", {"orders": qs, "section": "orders"})


@login_required
def order_detail(request, number):
    order = get_object_or_404(Order.objects.prefetch_related("items", "events", "shipments"),
                              number=number, user=request.user)
    events = [e for e in order.events.all() if e.customer_visible]
    return render(request, "accounts/order_detail.html", {"order": order, "events": events, "section": "orders"})


@login_required
def addresses(request):
    return render(request, "accounts/addresses.html", {"addresses": request.user.addresses.all(),
                                                       "section": "addresses"})


@login_required
def address_edit(request, pk=None):
    obj = get_object_or_404(Address, pk=pk, user=request.user) if pk else None
    form = AddressForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            addr = form.save(commit=False)
            addr.user = request.user
            if addr.is_default or not request.user.addresses.exclude(pk=addr.pk).exists():
                request.user.addresses.exclude(pk=addr.pk).update(is_default=False)
                addr.is_default = True
            addr.save()
        messages.success(request, "Address saved.")
        return redirect("accounts:addresses")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": "Edit address" if obj else "Add address", "section": "addresses",
        "back": reverse("accounts:addresses")})


@login_required
@require_POST
def address_delete(request, pk):
    get_object_or_404(Address, pk=pk, user=request.user).delete()
    messages.success(request, "Address removed.")
    return redirect("accounts:addresses")


@login_required
def vehicles(request):
    return render(request, "accounts/vehicles.html", {
        "vehicles": request.user.vehicles.select_related("make", "model", "generation"), "section": "vehicles"})


@login_required
def vehicle_edit(request, pk=None):
    obj = get_object_or_404(SavedVehicle, pk=pk, user=request.user) if pk else None
    form = VehicleForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            v = form.save(commit=False)
            v.user = request.user
            if v.is_primary or not request.user.vehicles.exclude(pk=v.pk).exists():
                request.user.vehicles.exclude(pk=v.pk).update(is_primary=False)
                v.is_primary = True
            v.save()
        messages.success(request, "Vehicle saved.")
        return redirect("accounts:vehicles")
    return render(request, "accounts/form_page.html", {
        "form": form, "title": "Edit vehicle" if obj else "Add a vehicle", "section": "vehicles",
        "back": reverse("accounts:vehicles")})


@login_required
@require_POST
def vehicle_delete(request, pk):
    get_object_or_404(SavedVehicle, pk=pk, user=request.user).delete()
    messages.success(request, "Vehicle removed.")
    return redirect("accounts:vehicles")


@login_required
def wishlist(request):
    items = request.user.wishlist.select_related("product").filter(product__status=Product.PUBLISHED)
    products = Product.objects.published().with_listing_data().filter(pk__in=[i.product_id for i in items])
    return render(request, "accounts/wishlist.html", {"products": products, "section": "wishlist"})


@require_POST
def wishlist_toggle(request):
    if not request.user.is_authenticated:
        nxt = _safe_next(request, "/")
        return JsonResponse({"login_url": f"{reverse('accounts:login')}?{urlencode({'next': nxt})}"}, status=401)
    product = Product.objects.published().filter(pk=request.POST.get("product")).first()
    if product is None:
        return JsonResponse({"error": "Product not found."}, status=404)
    item = WishlistItem.objects.filter(user=request.user, product=product).first()
    if item:
        item.delete()
        saved = False
    else:
        WishlistItem.objects.get_or_create(user=request.user, product=product)
        saved = True
    if not request.headers.get("Accept", "").startswith("application/json"):
        return redirect(_safe_next(request, product.get_absolute_url()))
    return JsonResponse({"saved": saved})


@login_required
def enquiries(request):
    u = request.user
    enq, quotes = Q(user=u), Q(user=u)
    if u.email_verified:
        # Guest records sent before registering are matched only once the email address is proven.
        enq |= Q(user__isnull=True, email__iexact=u.email)
        quotes |= Q(user__isnull=True, customer_email__iexact=u.email)
    return render(request, "accounts/enquiries.html", {
        "enquiries": Enquiry.objects.filter(enq),
        "quotes": Quote.objects.filter(quotes).exclude(status=Quote.DRAFT),
        "section": "enquiries"})


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user, prefix="p")
    pw_form = PasswordChangeForm(request.user, request.POST or None, prefix="pw")
    if request.method == "POST":
        if "save_profile" in request.POST and form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
        if "change_password" in request.POST and pw_form.is_valid():
            pw_form.save()
            update_session_auth_hash(request, pw_form.user)
            if request.user.is_staff_member:
                audit.log("auth.password_changed", request=request, target=request.user)
            messages.success(request, "Password changed.")
            return redirect("accounts:profile")
    if request.method == "POST" and "save_profile" not in request.POST:
        form = ProfileForm(instance=request.user, prefix="p")
    if request.method == "POST" and "change_password" not in request.POST:
        pw_form = PasswordChangeForm(request.user, prefix="pw")
    return render(request, "accounts/profile.html", {"form": form, "pw_form": pw_form, "section": "profile"})


@login_required
def security(request):
    """Set up or turn off two-step verification (required for staff)."""
    user = request.user
    secret = request.session.get("mfa_setup_secret")
    form = MFACodeForm(request.POST or None)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "enable" and secret and form.is_valid():
            if mfa.verify(secret, form.cleaned_data["code"], user.pk):
                user.mfa_secret, user.mfa_enabled = secret, True
                user.save(update_fields=["mfa_secret", "mfa_enabled"])
                request.session.pop("mfa_setup_secret", None)
                request.session["mfa_recovery_plain"] = recovery.generate(user)
                audit.log("auth.mfa_enabled", request=request, target=user)
                messages.success(request, "Two-step verification is on. Copy your recovery codes now — "
                                          "they won't be shown again.")
                return redirect(_safe_next(request, reverse("accounts:security")))
            form.add_error("code", "That code didn't match. Check the time on your phone and try again.")
        elif action == "recovery" and user.mfa_enabled and form.is_valid():
            if mfa.verify(user.mfa_secret, form.cleaned_data["code"], user.pk):
                request.session["mfa_recovery_plain"] = recovery.generate(user)
                audit.log("auth.recovery_regenerated", request=request, target=user,
                          summary="Recovery codes replaced")
                messages.success(request, "New recovery codes generated. The previous ones no longer work.")
                return redirect("accounts:security")
            form.add_error("code", "That code isn't valid.")
        elif action == "disable" and user.mfa_enabled and form.is_valid():
            if user.is_staff_member and getattr(settings, "STAFF_REQUIRE_MFA", True):
                messages.error(request, "Staff accounts must keep two-step verification on.")
            elif mfa.verify(user.mfa_secret, form.cleaned_data["code"], user.pk):
                user.mfa_secret, user.mfa_enabled = "", False
                user.save(update_fields=["mfa_secret", "mfa_enabled"])
                user.recovery_codes.all().delete()
                audit.log("auth.mfa_disabled", request=request, target=user)
                messages.success(request, "Two-step verification is off.")
                return redirect("accounts:security")
            else:
                form.add_error("code", "That code isn't valid.")
    ctx = {"form": form, "section": "security",
           "recovery_codes": request.session.pop("mfa_recovery_plain", None),
           "recovery_left": user.recovery_codes.filter(used_at__isnull=True).count() if user.mfa_enabled else 0}
    if not user.mfa_enabled:
        if not secret:
            secret = mfa.new_secret()
            request.session["mfa_setup_secret"] = secret
        uri = mfa.provisioning_uri(user, secret)
        ctx.update(secret=secret, qr=mfa.qr_svg(uri))
    return render(request, "accounts/security.html", ctx)
