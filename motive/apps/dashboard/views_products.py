import csv
import io
from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import F, Q, Sum
from django.forms import inlineformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from apps.catalog.models import (Brand, Category, Fitment, Product, ProductImage, ProductSpec, ProductVariant,
                                 ProductVideo, unique_slug)
from apps.commerce.models import OrderItem
from apps.content.media import create_image_asset
from apps.core import audit
from apps.core.csvutil import csv_response
from apps.core.permissions import has_perm
from apps.inventory import services as inventory
from apps.inventory.models import StockMovement

from .access import require, staff_required
from .forms import StyledMixin

SECTIONS = [("basics", "Basics"), ("pricing", "Pricing"), ("variants", "Options & stock"), ("media", "Images & video"),
            ("specs", "Specifications"), ("fitment", "Vehicle fitment"), ("info", "Install, warranty & shipping"),
            ("seo", "Search & SEO"), ("related", "Related products"), ("status", "Publishing")]


class ProductForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "sku", "short_description", "description", "category", "brand", "badge", "is_featured",
                  "price", "sale_price", "cost_price", "tax_class", "purchase_type", "lead_time", "track_inventory",
                  "fits_any_vehicle", "material", "colour", "finish", "weight_kg", "length_cm", "width_cm",
                  "height_cm", "is_oversized", "installation_info", "warranty_info", "shipping_info", "slug",
                  "seo_title", "seo_description", "related_products", "status", "published_at"]
        widgets = {"related_products": forms.SelectMultiple(attrs={"size": 8}),
                   "description": forms.Textarea(attrs={"rows": 10}),
                   "published_at": forms.DateTimeInput()}
        help_texts = {"slug": "Web address: /products/<slug>/. Changing it breaks old links — add a redirect.",
                      "published_at": "Leave blank to publish now. A future time schedules publication.",
                      "description": "Supports **bold**, *italic*, ## headings and - bullet lists."}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()
        self.fields["slug"].required = False
        if user is not None and not has_perm(user, "products.view_cost"):
            del self.fields["cost_price"]
        rel = self.fields["related_products"]
        rel.queryset = Product.objects.exclude(status=Product.ARCHIVED).exclude(pk=self.instance.pk).order_by("name")

    def clean(self):
        data = super().clean()
        price, sale = data.get("price"), data.get("sale_price")
        ptype = data.get("purchase_type")
        if sale is not None and price is None:
            self.add_error("sale_price", "Set a regular price before a sale price.")
        if sale is not None and price is not None and sale >= price:
            self.add_error("sale_price", "Sale price must be lower than the regular price.")
        if ptype != Product.QUOTE_ONLY and price is None and data.get("status") == Product.PUBLISHED:
            self.add_error("price", "Published products that can be bought online need a price. "
                                    "Use 'Quote only' if the price varies by vehicle.")
        slug = data.get("slug")
        if slug:
            data["slug"] = slugify(slug)
        return data


class VariantForm(StyledMixin, forms.ModelForm):
    opening_stock = forms.IntegerField(required=False, min_value=0, label="Opening stock",
                                       help_text="New options only. Change existing stock under Inventory.")

    class Meta:
        model = ProductVariant
        fields = ["sku", "name", "price", "sale_price", "low_stock_threshold", "allow_backorder", "is_default",
                  "is_active", "sort_order", "weight_kg"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()
        if self.instance.pk:
            del self.fields["opening_stock"]


class ImageForm(StyledMixin, forms.ModelForm):
    alt_text = forms.CharField(required=False, max_length=240, label="Alt text")

    class Meta:
        model = ProductImage
        fields = ["sort_order", "fit", "position", "variant"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()
        if self.instance.pk:
            self.fields["alt_text"].initial = self.instance.asset.alt_text
        self.fields["variant"].queryset = ProductVariant.objects.filter(product=self.instance.product_id) \
            if self.instance.product_id else ProductVariant.objects.none()


class FitmentForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Fitment
        fields = ["make", "model", "generation", "year_from", "year_to", "notes", "status"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style()
        self.fields["model"].queryset = self.fields["model"].queryset.select_related("make")
        self.fields["generation"].queryset = self.fields["generation"].queryset.select_related("model__make")

    def clean(self):
        data = super().clean()
        make, model, gen = data.get("make"), data.get("model"), data.get("generation")
        yf, yt = data.get("year_from"), data.get("year_to")
        if model and make and model.make_id != make.pk:
            self.add_error("model", "Model doesn't belong to that manufacturer.")
        if gen and model and gen.model_id != model.pk:
            self.add_error("generation", "Generation doesn't belong to that model.")
        if gen and not model:
            self.add_error("model", "Choose the model for this generation.")
        if yf and yt and yf > yt:
            self.add_error("year_to", "End year is before start year.")
        return data


VariantFormSet = inlineformset_factory(Product, ProductVariant, form=VariantForm, extra=1, can_delete=True)
ImageFormSet = inlineformset_factory(Product, ProductImage, form=ImageForm, extra=0, can_delete=True)
VideoFormSet = inlineformset_factory(Product, ProductVideo, fields=["url", "title", "sort_order"], extra=1,
                                     can_delete=True)
SpecFormSet = inlineformset_factory(Product, ProductSpec, fields=["label", "value", "sort_order"], extra=2,
                                    can_delete=True)
FitmentFormSet = inlineformset_factory(Product, Fitment, form=FitmentForm, extra=1, can_delete=True)


# ------------------------------------------------------------------ list
@staff_required("products.view")
def products(request):
    qs = Product.objects.select_related("category", "brand").prefetch_related("variants", "images__asset")
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(variants__sku__icontains=q)).distinct()
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    else:
        qs = qs.exclude(status=Product.ARCHIVED)
    if request.GET.get("category"):
        qs = qs.filter(category_id=request.GET["category"])
    if request.GET.get("type"):
        qs = qs.filter(purchase_type=request.GET["type"])
    stock = request.GET.get("stock")
    if stock == "low":
        qs = qs.filter(track_inventory=True, variants__is_active=True,
                       variants__stock_on_hand__lte=F("variants__stock_reserved") + F("variants__low_stock_threshold")
                       ).distinct()
    elif stock == "out":
        qs = qs.filter(track_inventory=True).exclude(variants__stock_on_hand__gt=F("variants__stock_reserved"))
    elif stock == "unverified":
        qs = qs.filter(fits_any_vehicle=False).exclude(fitments__status=Fitment.VERIFIED)
    if request.GET.get("export") == "csv":
        return _export(request, qs)
    page = Paginator(qs.order_by("-updated_at"), 40).get_page(request.GET.get("page"))
    return render(request, "dashboard/products.html", {
        "nav_key": "products", "page": page, "q": q, "categories": Category.objects.all(),
        "types": Product.PURCHASE_TYPES, "statuses": Product.STATUS_CHOICES,
        "can_edit": has_perm(request.user, "products.edit"),
    })


@require_POST
@staff_required("products.edit")
def products_bulk(request):
    ids = [int(i) for i in request.POST.getlist("ids") if i.isdigit()]
    action = request.POST.get("action")
    mapping = {"publish": Product.PUBLISHED, "draft": Product.DRAFT, "archive": Product.ARCHIVED}
    if not ids or action not in mapping:
        messages.error(request, "Select products and an action.")
        return redirect("dashboard:products")
    n = 0
    for p in Product.objects.filter(pk__in=ids):
        if action == "publish" and p.purchase_type != Product.QUOTE_ONLY and p.price is None:
            continue
        p.status = mapping[action]
        p.save()
        n += 1
    audit.log("products.bulk", request=request, summary=f"Bulk {action} on {n} products", data={"ids": ids})
    skipped = len(ids) - n
    messages.success(request, f"{n} product{'s' if n != 1 else ''} updated."
                     + (f" {skipped} skipped (no price set)." if skipped else ""))
    return redirect(request.POST.get("next") or "dashboard:products")


# ------------------------------------------------------------------ editor
def _formsets(request, product):
    data = request.POST if request.method == "POST" else None
    files = request.FILES if request.method == "POST" else None
    return {
        "variants": VariantFormSet(data, instance=product, prefix="var"),
        "images": ImageFormSet(data, files, instance=product, prefix="img"),
        "videos": VideoFormSet(data, instance=product, prefix="vid"),
        "specs": SpecFormSet(data, instance=product, prefix="spec"),
        "fitments": FitmentFormSet(data, instance=product, prefix="fit",
                                   queryset=Fitment.objects.select_related("make", "model", "generation")),
    }


@staff_required("products.view")
def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else Product()
    can_edit = has_perm(request.user, "products.edit")
    if request.method == "POST" and not can_edit:
        require(request, "products.edit")
    form = ProductForm(request.POST or None, instance=product, user=request.user)
    sets = _formsets(request, product)
    if request.method == "POST":
        valid = form.is_valid() and all(fs.is_valid() for fs in sets.values())
        uploads = request.FILES.getlist("new_images")
        if valid:
            try:
                with transaction.atomic():
                    _save_product(request, form, sets, uploads, is_new=not pk)
            except ValidationError as e:
                messages.error(request, " ".join(e.messages))
            except IntegrityError:
                messages.error(request, "A product or option with that SKU or web address already exists.")
            else:
                obj = form.instance
                messages.success(request, f"“{obj.name}” saved.")
                return redirect("dashboard:product_edit", pk=obj.pk)
        else:
            messages.error(request, "Please fix the highlighted fields.")
    stock = None
    if product.pk:
        stock = product.variants.aggregate(on_hand=Sum("stock_on_hand"), reserved=Sum("stock_reserved"))
    return render(request, "dashboard/product_edit.html", {
        "nav_key": "products", "form": form, "product": product, "sections": SECTIONS, "can_edit": can_edit,
        "stock": stock, "times_ordered": OrderItem.objects.filter(product=product).count() if product.pk else 0,
        **sets,
    })


def _save_product(request, form, sets, uploads, is_new):
    product = form.save(commit=False)
    if not product.slug:
        product.slug = unique_slug(Product, product.name, product.pk, max_length=200)
    if product.status == Product.PUBLISHED and not product.published_at:
        product.published_at = timezone.now()
    product.save()
    form.save_m2m()

    variants = sets["variants"]
    variants.instance = product
    saved = variants.save(commit=False)
    for obj in variants.deleted_objects:
        if OrderItem.objects.filter(variant=obj).exists() or obj.stock_reserved:
            obj.is_active = False
            obj.save(update_fields=["is_active"])
        else:
            obj.delete()
    opening = {}
    for vf in variants.forms:
        if vf.instance in saved and not vf.instance.pk and vf.cleaned_data.get("opening_stock"):
            opening[vf.instance.sku] = vf.cleaned_data["opening_stock"]
    for v in saved:
        v.product = product
        v.save()
    if not product.variants.exists():
        ProductVariant.objects.create(product=product, sku=product.sku, is_default=True)
    defaults = product.variants.filter(is_default=True, is_active=True)
    if defaults.count() != 1:
        first = product.variants.filter(is_active=True).first()
        product.variants.update(is_default=False)
        if first:
            ProductVariant.objects.filter(pk=first.pk).update(is_default=True)
    for v in product.variants.filter(sku__in=opening):
        inventory.adjust_stock(v.pk, set_to=opening[v.sku], reason=StockMovement.RECEIVED,
                               note="Opening stock", actor=request.user)

    images = sets["images"]
    images.instance = product
    for imf in images.forms:
        if imf in images.deleted_forms or not imf.instance.pk:
            continue
        alt = imf.cleaned_data.get("alt_text", "")
        if alt != imf.instance.asset.alt_text:
            imf.instance.asset.alt_text = alt
            imf.instance.asset.save(update_fields=["alt_text", "updated_at"])
    images.save()
    start = (product.images.order_by("-sort_order").values_list("sort_order", flat=True).first() or 0) + 1
    for i, f in enumerate(uploads[:12]):
        try:
            asset = create_image_asset(f, user=request.user, folder="products", alt_text=product.name)
        except ValidationError as e:
            raise ValidationError(f"{f.name}: {' '.join(e.messages)}")
        ProductImage.objects.create(product=product, asset=asset, sort_order=start + i)

    for key in ("videos", "specs"):
        fs = sets[key]
        fs.instance = product
        fs.save()

    fits = sets["fitments"]
    fits.instance = product
    for fobj in fits.save(commit=False):
        if fobj.status == Fitment.VERIFIED and not fobj.verified_by_id:
            fobj.verified_by = request.user
        if fobj.status != Fitment.VERIFIED:
            fobj.verified_by = None
        fobj.product = product
        fobj.save()
    for fobj in fits.deleted_objects:
        fobj.delete()

    audit.log("product.create" if is_new else "product.update", request=request, target=product,
              summary=f"{'Created' if is_new else 'Updated'} product {product.sku}",
              data={"changed": form.changed_data})


@require_POST
@staff_required("products.edit")
def product_duplicate(request, pk):
    src = get_object_or_404(Product.objects.prefetch_related("variants", "images", "specs", "fitments", "videos",
                                                             "related_products"), pk=pk)
    with transaction.atomic():
        copy = Product.objects.get(pk=pk)
        copy.pk = None
        copy.id = None
        copy.name = f"{src.name} (copy)"
        copy.slug = unique_slug(Product, copy.name, None, max_length=200)
        copy.sku = _unique_sku(f"{src.sku}-COPY")
        copy.status = Product.DRAFT
        copy.published_at = None
        copy.legacy_id = ""
        copy.save()
        copy.related_products.set(src.related_products.all())
        for v in src.variants.all():
            ProductVariant.objects.create(product=copy, sku=_unique_sku(f"{v.sku}-COPY"), name=v.name, price=v.price,
                                          sale_price=v.sale_price, low_stock_threshold=v.low_stock_threshold,
                                          allow_backorder=v.allow_backorder, is_default=v.is_default,
                                          is_active=v.is_active, sort_order=v.sort_order, weight_kg=v.weight_kg)
        for im in src.images.all():
            ProductImage.objects.create(product=copy, asset=im.asset, sort_order=im.sort_order, fit=im.fit,
                                        position=im.position)
        for s in src.specs.all():
            ProductSpec.objects.create(product=copy, label=s.label, value=s.value, sort_order=s.sort_order)
        for vd in src.videos.all():
            ProductVideo.objects.create(product=copy, url=vd.url, title=vd.title, sort_order=vd.sort_order)
        for f in src.fitments.all():
            Fitment.objects.create(product=copy, make=f.make, model=f.model, generation=f.generation,
                                   year_from=f.year_from, year_to=f.year_to, notes=f.notes, status=f.status,
                                   verified_by=f.verified_by)
        audit.log("product.duplicate", request=request, target=copy, summary=f"Duplicated {src.sku} → {copy.sku}")
    messages.success(request, "Duplicated as a draft. Stock starts at zero.")
    return redirect("dashboard:product_edit", pk=copy.pk)


def _unique_sku(base):
    sku, n = base[:60], 2
    while Product.objects.filter(sku=sku).exists() or ProductVariant.objects.filter(sku=sku).exists():
        sku = f"{base[:56]}-{n}"
        n += 1
    return sku


@require_POST
@staff_required("products.edit")
def product_archive(request, pk):
    p = get_object_or_404(Product, pk=pk)
    p.status = Product.DRAFT if p.status == Product.ARCHIVED else Product.ARCHIVED
    p.save()
    audit.log("product.archive", request=request, target=p, summary=f"{p.sku} → {p.status}")
    messages.success(request, "Product archived — hidden from the shop, history kept." if p.status == Product.ARCHIVED
                     else "Product restored as a draft.")
    return redirect("dashboard:product_edit", pk=pk)


# ------------------------------------------------------------------ CSV
CSV_FIELDS = ["sku", "name", "slug", "status", "purchase_type", "category", "brand", "price", "sale_price",
              "cost_price", "tax_class", "stock", "track_inventory", "fits_any_vehicle", "short_description",
              "description", "material", "colour", "finish", "weight_kg", "is_oversized", "lead_time", "badge",
              "seo_title", "seo_description"]


def _export(request, qs):
    require(request, "products.view")
    show_cost = has_perm(request.user, "products.view_cost")
    rows = []
    for p in qs.prefetch_related("variants"):
        dv = p.default_variant
        rows.append([p.sku, p.name, p.slug, p.status, p.purchase_type, p.category.name if p.category else "",
                     p.brand.name if p.brand else "", p.price, p.sale_price, p.cost_price if show_cost else "",
                     p.tax_class, dv.stock_on_hand if dv else "", int(p.track_inventory), int(p.fits_any_vehicle),
                     p.short_description, p.description, p.material, p.colour, p.finish, p.weight_kg,
                     int(p.is_oversized), p.lead_time, p.badge, p.seo_title, p.seo_description])
    audit.log("products.export", request=request, summary=f"Exported {len(rows)} products")
    return csv_response("motive-products.csv", CSV_FIELDS, rows)


def _dec(val, field, errors):
    val = (val or "").strip().replace("$", "").replace(",", "")
    if val == "":
        return None
    try:
        d = Decimal(val)
    except InvalidOperation:
        errors.append(f"{field}: '{val}' isn't a number")
        return None
    if d < 0:
        errors.append(f"{field} can't be negative")
    return d


def _bool(val):
    return str(val).strip().lower() in ("1", "true", "yes", "y")


def parse_import(text):
    """Validate rows without saving. Returns (rows, fatal_error)."""
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "sku" not in reader.fieldnames or "name" not in reader.fieldnames:
        return [], "The file needs at least 'sku' and 'name' columns. Download the template to see the format."
    rows, seen = [], set()
    types, statuses = dict(Product.PURCHASE_TYPES), dict(Product.STATUS_CHOICES)
    for i, raw in enumerate(reader, start=2):
        if i > 2001:
            return rows, "Import is limited to 2,000 rows at a time."
        r = {k: (v or "").strip() for k, v in raw.items() if k}
        errors = []
        sku = r.get("sku", "")
        if not sku:
            errors.append("missing SKU")
        elif sku in seen:
            errors.append("duplicate SKU in file")
        seen.add(sku)
        if not r.get("name"):
            errors.append("missing name")
        price = _dec(r.get("price"), "price", errors)
        sale = _dec(r.get("sale_price"), "sale_price", errors)
        cost = _dec(r.get("cost_price"), "cost_price", errors)
        weight = _dec(r.get("weight_kg"), "weight_kg", errors)
        if sale is not None and (price is None or sale >= price):
            errors.append("sale_price must be lower than price")
        ptype = r.get("purchase_type") or Product.STANDARD
        if ptype not in types:
            errors.append(f"unknown purchase_type '{ptype}'")
        status = r.get("status") or Product.DRAFT
        if status not in statuses:
            errors.append(f"unknown status '{status}'")
        if status == Product.PUBLISHED and price is None and ptype != Product.QUOTE_ONLY:
            errors.append("published products need a price (or purchase_type quote_only)")
        stock = r.get("stock", "")
        if stock and not stock.lstrip("-").isdigit():
            errors.append("stock must be a whole number")
        elif stock and int(stock) < 0:
            errors.append("stock can't be negative")
        if r.get("tax_class") and r["tax_class"] not in dict(Product.TAX_CLASSES):
            errors.append("tax_class must be taxable or gst_free")
        existing = Product.objects.filter(sku=sku).first() if sku else None
        if not existing and sku and ProductVariant.objects.filter(sku=sku).exclude(product__sku=sku).exists():
            errors.append("SKU is already used by another product's option")
        rows.append({"line": i, "data": r, "errors": errors, "action": "update" if existing else "create",
                     "parsed": {"price": price, "sale_price": sale, "cost_price": cost, "weight_kg": weight,
                                "purchase_type": ptype, "status": status}})
    return rows, None


@transaction.atomic
def apply_import(rows, user, request=None):
    created = updated = 0
    cats = {c.name.lower(): c for c in Category.objects.all()}
    brands = {b.name.lower(): b for b in Brand.objects.all()}
    can_cost = has_perm(user, "products.view_cost")
    for row in rows:
        if row["errors"]:
            continue
        r, pv = row["data"], row["parsed"]
        p = Product.objects.filter(sku=r["sku"]).first() or Product(sku=r["sku"])
        is_new = p.pk is None
        p.name = r["name"][:180]
        if r.get("slug"):
            p.slug = unique_slug(Product, r["slug"], p.pk, max_length=200)
        for f in ("price", "sale_price", "weight_kg"):
            setattr(p, f, pv[f])
        if can_cost and "cost_price" in r:
            p.cost_price = pv["cost_price"]
        p.purchase_type, p.status = pv["purchase_type"], pv["status"]
        if r.get("tax_class"):
            p.tax_class = r["tax_class"]
        for f in ("short_description", "description", "material", "colour", "finish", "lead_time", "badge",
                  "seo_title", "seo_description"):
            if f in r:
                setattr(p, f, r[f][: Product._meta.get_field(f).max_length or None] if r[f] else "")
        for f in ("track_inventory", "fits_any_vehicle", "is_oversized"):
            if r.get(f, "") != "":
                setattr(p, f, _bool(r[f]))
        if r.get("category"):
            key = r["category"].lower()
            if key not in cats:
                cats[key] = Category.objects.create(name=r["category"][:80])
            p.category = cats[key]
        if r.get("brand"):
            key = r["brand"].lower()
            if key not in brands:
                brands[key] = Brand.objects.create(name=r["brand"][:80])
            p.brand = brands[key]
        p.save()
        v = p.variants.filter(is_default=True).first() or p.variants.first()
        if v is None:
            v = ProductVariant.objects.create(product=p, sku=p.sku, is_default=True)
        if r.get("stock", "") != "":
            inventory.adjust_stock(v.pk, set_to=int(r["stock"]), note="CSV import", actor=user)
        created += is_new
        updated += not is_new
    audit.log("products.import", request=request, actor=user, summary=f"CSV import: {created} created, {updated} updated")
    return created, updated


IMPORT_SESSION = "product_import_csv"


@staff_required("products.edit")
def products_import(request):
    rows, error = [], None
    if request.method == "POST" and request.FILES.get("file"):
        f = request.FILES["file"]
        if f.size > 2 * 1024 * 1024:
            error = "File is too large (max 2 MB)."
        else:
            try:
                text = f.read().decode("utf-8-sig")
            except UnicodeDecodeError:
                error = "Save the file as CSV UTF-8 and try again."
            else:
                rows, error = parse_import(text)
                if not error:
                    request.session[IMPORT_SESSION] = text
    elif request.method == "POST" and request.POST.get("confirm"):
        text = request.session.pop(IMPORT_SESSION, None)
        if not text:
            messages.error(request, "Upload the file again — the preview expired.")
            return redirect("dashboard:products_import")
        rows, error = parse_import(text)
        if not error:
            created, updated = apply_import(rows, request.user, request)
            skipped = sum(1 for r in rows if r["errors"])
            messages.success(request, f"Import complete: {created} created, {updated} updated"
                             + (f", {skipped} rows skipped with errors." if skipped else "."))
            return redirect("dashboard:products")
    elif request.GET.get("template"):
        return csv_response("motive-products-template.csv", CSV_FIELDS, [[
            "EXAMPLE-SKU-1", "Example product name", "", "draft", "standard", "Grilles", "", "499.00", "", "",
            "taxable", "3", "1", "0", "Short summary", "Full description", "ABS", "Gloss black", "", "4.5", "0", "",
            "", "", ""]])
    return render(request, "dashboard/products_import.html", {
        "nav_key": "products", "rows": rows, "error": error, "fields": CSV_FIELDS,
        "ok_count": sum(1 for r in rows if not r["errors"]), "err_count": sum(1 for r in rows if r["errors"]),
    })
