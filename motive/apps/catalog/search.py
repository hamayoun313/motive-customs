"""Product search and filtering against real catalogue data."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from django.db.models import Case, Exists, F, IntegerField, OuterRef, Q, Value, When
from django.db.models.functions import Coalesce

from apps.vehicles.models import Generation, Make, VehicleModel

from .models import Category, Fitment, Product, ProductVariant

SORTS = {
    "relevance": "Relevance",
    "newest": "Newest",
    "price_asc": "Price: low to high",
    "price_desc": "Price: high to low",
    "name": "Name A–Z",
}


@dataclass
class VehicleFilter:
    make: Make = None
    model: VehicleModel = None
    generation: Generation = None
    year: int = None

    @property
    def active(self):
        return self.make is not None

    def label(self):
        bits = [str(self.year) if self.year else "", self.make.name if self.make else "",
                self.model.name if self.model else "", self.generation.name if self.generation else ""]
        return " ".join(b for b in bits if b)

    def as_params(self):
        out = {}
        if self.make:
            out["make"] = self.make.slug
        if self.model:
            out["model"] = self.model.slug
        if self.generation:
            out["gen"] = self.generation.pk
        if self.year:
            out["year"] = self.year
        return out


def parse_vehicle(params):
    vf = VehicleFilter()
    make = params.get("make")
    if make:
        vf.make = Make.objects.filter(Q(slug=make) | Q(pk=make if str(make).isdigit() else 0), is_active=True).first()
    if vf.make and params.get("model"):
        m = params["model"]
        vf.model = VehicleModel.objects.filter(Q(slug=m) | Q(pk=m if str(m).isdigit() else 0), make=vf.make).first()
    if vf.model and params.get("gen") and str(params["gen"]).isdigit():
        vf.generation = Generation.objects.filter(pk=params["gen"], model=vf.model).first()
    year = params.get("year")
    if year and str(year).isdigit() and 1950 <= int(year) <= 2100:
        vf.year = int(year)
    return vf


def _decimal(v):
    try:
        return Decimal(v) if v not in (None, "") else None
    except InvalidOperation:
        return None


def search_products(params, base=None):
    """Returns (queryset, context dict). `params` is a QueryDict/dict of filters."""
    qs = (base if base is not None else Product.objects.published()).with_listing_data()
    qs = qs.prefetch_related("fitments")
    ctx = {}

    term = (params.get("q") or "").strip()[:100]
    if term:
        words = term.lower().split()
        for w in words:
            fit_match = Fitment.objects.filter(product=OuterRef("pk")).filter(
                Q(make__name__icontains=w) | Q(model__name__icontains=w) | Q(generation__name__iexact=w)
                | Q(generation__chassis_code__iexact=w))
            qs = qs.filter(
                Q(search_text__contains=w) | Q(name__icontains=w) | Q(sku__icontains=w)
                | Q(variants__sku__icontains=w) | Q(description__icontains=w) | Exists(fit_match)
            )
        qs = qs.distinct()
        qs = qs.annotate(rank=Case(
            When(sku__iexact=term, then=Value(100)),
            When(name__icontains=term, then=Value(50)),
            When(short_description__icontains=term, then=Value(20)),
            default=Value(0), output_field=IntegerField()))
        ctx["q"] = term

    cat = params.get("category")
    if cat:
        category = Category.objects.filter(slug=cat, is_active=True).first()
        if category:
            ids = [category.pk] + list(category.children.filter(is_active=True).values_list("pk", flat=True))
            qs = qs.filter(category_id__in=ids)
            ctx["category"] = category

    brands = [b for b in (params.getlist("brand") if hasattr(params, "getlist") else [params.get("brand")]) if b]
    if brands:
        qs = qs.filter(brand__slug__in=brands)
        ctx["brands_selected"] = brands

    materials = [m for m in (params.getlist("material") if hasattr(params, "getlist") else [params.get("material")]) if m]
    if materials:
        qs = qs.filter(material__in=materials)
        ctx["materials_selected"] = materials

    lo, hi = _decimal(params.get("min_price")), _decimal(params.get("max_price"))
    qs = qs.annotate(effective_price=Coalesce("sale_price", "price"))
    if lo is not None:
        qs = qs.filter(effective_price__gte=lo)
    if hi is not None:
        qs = qs.filter(effective_price__lte=hi)

    avail = params.get("availability")
    if avail == "in_stock":
        in_stock = ProductVariant.objects.filter(product=OuterRef("pk"), is_active=True)
        qs = qs.filter(Q(track_inventory=False, price__isnull=False) | Exists(
            in_stock.filter(stock_on_hand__gt=F("stock_reserved"))
        )).exclude(purchase_type=Product.QUOTE_ONLY)
    elif avail == "buy_online":
        qs = qs.exclude(purchase_type=Product.QUOTE_ONLY).filter(price__isnull=False)
    elif avail == "quote":
        qs = qs.filter(Q(purchase_type=Product.QUOTE_ONLY) | Q(price__isnull=True))

    vf = parse_vehicle(params)
    ctx["vehicle"] = vf
    if vf.active:
        fits = Fitment.objects.filter(product=OuterRef("pk")).matching(vf.make, vf.model, vf.generation, vf.year)
        include_universal = params.get("universal", "1") != "0"
        cond = Exists(fits)
        if include_universal:
            cond = cond | Q(fits_any_vehicle=True)
        qs = qs.filter(cond)

    sort = params.get("sort") or ("relevance" if term else "featured")
    ctx["sort"] = sort
    if sort == "price_asc":
        qs = qs.order_by(Coalesce("sale_price", "price").asc(nulls_last=True), "name")
    elif sort == "price_desc":
        qs = qs.order_by(Coalesce("sale_price", "price").desc(nulls_last=True), "name")
    elif sort == "newest":
        qs = qs.order_by("-published_at", "-id")
    elif sort == "name":
        qs = qs.order_by("name")
    elif sort == "relevance" and term:
        qs = qs.order_by("-rank", "-is_featured", "name")
    else:
        qs = qs.order_by("-is_featured", "name")
    return qs, ctx


def facet_options(base=None):
    qs = base if base is not None else Product.objects.published()
    from .models import Brand
    return {
        "categories": Category.objects.filter(is_active=True, parent__isnull=True, products__in=qs).distinct(),
        "brands": Brand.objects.filter(is_active=True, products__in=qs).distinct(),
        "materials": sorted({m for m in qs.exclude(material="").values_list("material", flat=True)}),
        "makes": Make.objects.filter(is_active=True),
    }


def suggestions(term, limit=6):
    term = (term or "").strip()
    if len(term) < 2:
        return {"products": [], "categories": [], "vehicles": []}
    qs, _ = search_products({"q": term, "sort": "relevance"})
    products = [{"name": p.name, "url": p.get_absolute_url(), "sku": p.sku,
                 "price": str(p.current_price) if p.current_price is not None else None,
                 "image": p.primary_image.asset.thumb_url if p.primary_image else ""} for p in qs[:limit]]
    cats = [{"name": c.name, "url": c.get_absolute_url()} for c in
            Category.objects.filter(is_active=True, name__icontains=term)[:3]]
    vehicles = [{"name": str(m), "url": f"/vehicles/{m.make.slug}/{m.slug}/"} for m in
                VehicleModel.objects.select_related("make").filter(
                    Q(name__icontains=term) | Q(make__name__icontains=term), is_active=True)[:4]]
    return {"products": products, "categories": cats, "vehicles": vehicles}
