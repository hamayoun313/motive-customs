import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Prefetch, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from apps.catalog import search
from apps.catalog.models import Category, Fitment, Product, ProductReview
from apps.commerce import cart as cart_service
from apps.commerce import pricing
from apps.commerce.checkout import PURCHASE_NOTES, CheckoutError, place_order
from apps.commerce.models import Order
from apps.content.models import FAQ, Article, HomepageSection, NewsletterSubscriber, Page, Testimonial
from apps.core import ratelimit
from apps.gallery.models import Project
from apps.payments import stripe_service
from apps.services.enquiries import create_enquiry
from apps.services.models import Enquiry, Quote, Service
from apps.vehicles.models import Generation, Make, VehicleModel

from .forms import CheckoutForm, ContactForm, NewsletterForm, OrderLookupForm, QuoteForm

logger = logging.getLogger(__name__)
PAGE_SIZE = 24
AVAILABILITY_CHOICES = [("", "Any"), ("in_stock", "In stock now"), ("buy_online", "Buy online"),
                        ("quote", "Quote / enquiry")]
RECENT_KEY = "recently_viewed"


# ------------------------------------------------------------------ home
def home(request):
    sections = list(HomepageSection.objects.filter(is_visible=True)
                    .select_related("image").prefetch_related("products", "projects"))
    published = Product.objects.published().with_listing_data().prefetch_related("fitments")
    ctx = {"sections": sections, "all_makes": Make.objects.filter(is_active=True)}
    for s in sections:
        if s.kind == "products":
            chosen = list(s.products.all())
            s.items = [p for p in published.filter(pk__in=[p.pk for p in chosen])] if chosen else \
                list(published.filter(is_featured=True)[: s.item_limit] or published[: s.item_limit])
        elif s.kind == "categories":
            s.items = list(Category.objects.filter(is_active=True, is_featured=True).select_related("image")[: s.item_limit or 6])
        elif s.kind == "makes":
            s.items = list(Make.objects.filter(is_active=True, is_featured=True)[:16])
        elif s.kind in ("projects", "before_after"):
            chosen = list(s.projects.filter(status=Project.PUBLISHED))
            qs = Project.objects.filter(status=Project.PUBLISHED).prefetch_related("images__asset")
            if s.kind == "before_after":
                qs = qs.filter(images__kind="before").filter(images__kind="after").distinct()
            s.items = chosen or list(qs[: s.item_limit or 3])
        elif s.kind == "services":
            s.items = list(Service.objects.filter(is_published=True).select_related("hero_image")[: s.item_limit or 6])
        elif s.kind == "news":
            s.items = list(Article.objects.published().select_related("cover")[: s.item_limit or 3])
        elif s.kind == "testimonials":
            s.items = list(Testimonial.objects.filter(is_published=True, permission_confirmed=True)[:6])
    return render(request, "storefront/home.html", ctx)


# ------------------------------------------------------------------ catalogue
def _paginate(request, qs):
    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("page"))
    return page


def shop(request, category_slug=None):
    params = request.GET.copy()
    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        params["category"] = category.slug
    qs, ctx = search.search_products(params)
    page = _paginate(request, qs)
    crumbs = [("Home", "/"), ("Shop", reverse("storefront:shop"))]
    if category:
        crumbs.append((category.name, None))
    ctx.update({
        "page": page, "products": page.object_list, "facets": search.facet_options(), "sorts": search.SORTS,
        "category": category or ctx.get("category"), "crumbs": crumbs, "total": page.paginator.count,
        "params": params, "availability_choices": AVAILABILITY_CHOICES,
    })
    if request.headers.get("X-Requested-With") == "fetch":
        return render(request, "storefront/partials/product_results.html", ctx)
    return render(request, "storefront/shop.html", ctx)


def search_view(request):
    return shop(request)


@require_GET
def search_suggest(request):
    return JsonResponse(search.suggestions(request.GET.get("q", "")))


def legacy_shop(request):
    """Old shop.html?p=<id> deep links."""
    legacy = request.GET.get("p")
    if legacy:
        p = Product.objects.published().filter(legacy_id=legacy).first()
        if p:
            return redirect(p.get_absolute_url(), permanent=True)
    return redirect("storefront:shop", permanent=True)


def product_detail(request, slug):
    qs = Product.objects.select_related("category", "brand").prefetch_related(
        "images__asset", "variants", "videos", "specs",
        Prefetch("fitments", queryset=Fitment.objects.select_related("make", "model", "generation")))
    product = qs.filter(slug=slug).first()
    if product is None:
        raise Http404
    preview = request.GET.get("preview") == "1" and getattr(request.user, "is_staff_member", False)
    if not product.is_live and not preview:
        raise Http404
    related = list(product.related_products.published().with_listing_data()[:4])
    if len(related) < 4 and product.category_id:
        related += list(Product.objects.published().with_listing_data().filter(category=product.category)
                        .exclude(pk__in=[product.pk] + [r.pk for r in related])[: 4 - len(related)])
    recent_ids = [i for i in request.session.get(RECENT_KEY, []) if i != product.pk]
    recent = sorted(Product.objects.published().with_listing_data().filter(pk__in=recent_ids[:8]),
                    key=lambda p: recent_ids.index(p.pk))[:4]
    request.session[RECENT_KEY] = ([product.pk] + recent_ids)[:12]

    vehicle = search.parse_vehicle(request.GET)
    fit_result = None
    if vehicle.active:
        matches = product.fitments.matching(vehicle.make, vehicle.model, vehicle.generation, vehicle.year)
        if product.fits_any_vehicle:
            fit_result = "universal"
        elif matches.filter(status=Fitment.VERIFIED).exists():
            fit_result = "verified"
        elif matches.exists():
            fit_result = "unconfirmed"
        else:
            fit_result = "no_match"
    in_wishlist = request.user.is_authenticated and request.user.wishlist.filter(product=product).exists()
    projects = product.projects.filter(status=Project.PUBLISHED)[:3]
    reviews = product.reviews.filter(status="published").select_related("user")
    own_review = product.reviews.filter(user=request.user).first() if request.user.is_authenticated else None
    bought = (request.user.is_authenticated and Order.objects.filter(
        user=request.user, payment_status=Order.PAY_PAID, items__product=product).exists())
    crumbs = [("Home", "/"), ("Shop", reverse("storefront:shop"))]
    if product.category:
        crumbs.append((product.category.name, product.category.get_absolute_url()))
    crumbs.append((product.name, None))
    return render(request, "storefront/product.html", {
        "product": product, "related": related, "recent": recent, "vehicle": vehicle, "fit_result": fit_result,
        "makes": Make.objects.filter(is_active=True), "in_wishlist": in_wishlist, "projects": projects,
        "purchase_note": PURCHASE_NOTES.get(product.purchase_type, ""), "crumbs": crumbs, "preview": preview,
        "shipping_page": Page.objects.published().filter(slug="shipping").first(),
        "returns_page": Page.objects.published().filter(slug="returns").first(),
        "reviews": reviews, "own_review": own_review, "can_review": bought and own_review is None,
        "review_count": reviews.count(),
        "review_average": (sum(r.rating for r in reviews) / reviews.count()) if reviews else None,
    })


@login_required
@require_POST
def submit_review(request, slug):
    product = get_object_or_404(Product.objects.published(), slug=slug)
    if product.reviews.filter(user=request.user).exists():
        messages.info(request, "You've already reviewed this product.")
        return redirect(product.get_absolute_url())
    if not Order.objects.filter(user=request.user, payment_status=Order.PAY_PAID, items__product=product).exists():
        messages.error(request, "Reviews are limited to customers who have paid for this product.")
        return redirect(product.get_absolute_url())
    try:
        rating = int(request.POST.get("rating", ""))
    except ValueError:
        rating = 0
    title = (request.POST.get("title") or "").strip()[:120]
    body = (request.POST.get("body") or "").strip()[:2000]
    if rating not in range(1, 6) or not title or len(body) < 10:
        messages.error(request, "Choose a rating from 1 to 5, add a title, and write at least a short review.")
        return redirect(product.get_absolute_url())
    ProductReview.objects.create(product=product, user=request.user, rating=rating, title=title, body=body,
                                 verified_purchase=True)
    messages.success(request, "Thanks. Your review is waiting for a staff member to approve it before it appears.")
    return redirect(product.get_absolute_url())


# ------------------------------------------------------------------ vehicles
def vehicles(request):
    makes = Make.objects.filter(is_active=True).prefetch_related("models")
    vf = search.parse_vehicle(request.GET)
    if vf.make and vf.model:
        url = reverse("storefront:vehicle_products", args=[vf.make.slug, vf.model.slug])
        extra = {k: v for k, v in vf.as_params().items() if k in ("gen", "year")}
        return redirect(url + ("?" + "&".join(f"{k}={v}" for k, v in extra.items()) if extra else ""))
    if vf.make:
        return redirect("storefront:vehicle_make", vf.make.slug)
    return render(request, "storefront/vehicles.html", {"makes": makes})


def vehicle_make(request, make_slug):
    make = get_object_or_404(Make, slug=make_slug, is_active=True)
    models = make.models.filter(is_active=True)
    return render(request, "storefront/vehicle_make.html", {"make": make, "models": models,
                                                             "makes": Make.objects.filter(is_active=True)})


def vehicle_products(request, make_slug, model_slug):
    make = get_object_or_404(Make, slug=make_slug, is_active=True)
    model = get_object_or_404(VehicleModel, make=make, slug=model_slug, is_active=True)
    params = request.GET.copy()
    params["make"], params["model"] = make.slug, model.slug
    qs, ctx = search.search_products(params)
    page = _paginate(request, qs)
    ctx.update({
        "page": page, "products": page.object_list, "make": make, "model": model, "total": page.paginator.count,
        "generations": model.generations.filter(is_active=True), "sorts": search.SORTS, "params": params,
        "makes": Make.objects.filter(is_active=True),
        "crumbs": [("Home", "/"), ("Vehicles", reverse("storefront:vehicles")), (make.name,
                   reverse("storefront:vehicle_make", args=[make.slug])), (model.name, None)],
    })
    return render(request, "storefront/vehicle_products.html", ctx)


@require_GET
def vehicle_options(request):
    """Dependent dropdown data for the vehicle selector (no JS framework needed)."""
    make = request.GET.get("make")
    model = request.GET.get("model")
    if model:
        gens = Generation.objects.filter(model__slug=model, model__make__slug=make, is_active=True)
        years = set()
        for g in gens:
            years.update(range(g.year_start, (g.year_end or timezone.now().year) + 1))
        return JsonResponse({"generations": [{"id": g.pk, "name": f"{g.name}{' ' + g.series if g.series else ''} ({g.years_display})",
                                              "start": g.year_start, "end": g.year_end} for g in gens],
                             "years": sorted(years, reverse=True)})
    if make:
        models = VehicleModel.objects.filter(make__slug=make, is_active=True)
        return JsonResponse({"models": [{"slug": m.slug, "name": m.name} for m in models]})
    return JsonResponse({"makes": [{"slug": m.slug, "name": m.name} for m in Make.objects.filter(is_active=True)]})


# ------------------------------------------------------------------ services / builds
def services(request):
    items = Service.objects.filter(is_published=True).select_related("hero_image")
    return render(request, "storefront/services.html", {"services": items})


def legacy_services(request):
    return redirect("storefront:services", permanent=True)


def service_detail(request, slug):
    service = get_object_or_404(Service.objects.prefetch_related("faqs", "gallery"), slug=slug, is_published=True)
    projects = service.projects.filter(status=Project.PUBLISHED)[:3]
    others = Service.objects.filter(is_published=True).exclude(pk=service.pk)[:3]
    return render(request, "storefront/service_detail.html", {"service": service, "projects": projects,
                                                               "others": others})


def builds(request):
    qs = Project.objects.filter(status=Project.PUBLISHED).select_related("make", "cover").prefetch_related("images__asset")
    make = request.GET.get("make")
    if make:
        qs = qs.filter(make__slug=make)
    return render(request, "storefront/builds.html", {
        "projects": qs, "makes": Make.objects.filter(project__status=Project.PUBLISHED).distinct(), "make": make})


def project_detail(request, slug):
    project = get_object_or_404(Project.objects.prefetch_related("images__asset", "products", "services"), slug=slug)
    if project.status != Project.PUBLISHED and not getattr(request.user, "is_staff_member", False):
        raise Http404
    return render(request, "storefront/project_detail.html", {
        "project": project, "products": project.products.published().with_listing_data(),
        "services": project.services.filter(is_published=True)})


# ------------------------------------------------------------------ content
def page(request, slug):
    obj = Page.objects.filter(slug=slug).select_related("hero_image").first()
    if obj is None or (not obj.is_live and not (request.GET.get("preview") == "1"
                                                and getattr(request.user, "is_staff_member", False))):
        raise Http404
    return render(request, "storefront/page.html", {"page": obj})


def faq(request):
    items = FAQ.objects.filter(is_published=True)
    groups = {}
    for f in items:
        groups.setdefault(f.category or "General", []).append(f)
    return render(request, "storefront/faq.html", {"groups": groups})


def news(request):
    return render(request, "storefront/news.html", {"articles": Article.objects.published().select_related("cover")})


def article(request, slug):
    obj = get_object_or_404(Article, slug=slug)
    if not obj.is_live and not getattr(request.user, "is_staff_member", False):
        raise Http404
    return render(request, "storefront/article.html", {"article": obj})


def _enquiry_rate_ok(request):
    return ratelimit.request_allowed(request, "enquiry", 8, 3600)


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST":
        if not _enquiry_rate_ok(request):
            messages.error(request, "Too many messages from your connection. Please try again later or call us.")
        elif form.is_valid():
            d = form.cleaned_data
            enquiry = create_enquiry(kind=Enquiry.CONTACT, user=request.user, source_page=request.path, data={
                "name": d["name"], "email": d["email"], "phone": d["phone"], "subject": d["subject"],
                "message": d["message"]})
            return redirect(reverse("storefront:enquiry_thanks") + f"?ref={enquiry.reference}")
    return render(request, "storefront/contact.html", {"form": form})


def quote(request):
    services_qs = Service.objects.filter(is_published=True)
    initial = {}
    if request.method == "GET":
        if request.GET.get("service"):
            s = services_qs.filter(Q(slug=request.GET["service"]) | Q(legacy_anchor=request.GET["service"])).first()
            initial["service"] = s.slug if s else ""
        if request.GET.get("product"):
            initial["product"] = request.GET["product"][:200]
            initial["service"] = "product-inquiry"
            initial["requested_modifications"] = f"I'm interested in: {request.GET['product'][:200]}"
        if request.user.is_authenticated:
            initial.update(name=request.user.full_name, email=request.user.email, phone=request.user.phone)
            v = request.user.vehicles.select_related("make", "model").first()
            if v:
                initial.update(vehicle_make=v.make.name, vehicle_model=v.model.name, vehicle_year=v.year or "")
    form = QuoteForm(request.POST or None, request.FILES or None, services=services_qs, initial=initial)
    if request.method == "POST":
        if not _enquiry_rate_ok(request):
            messages.error(request, "Too many requests from your connection. Please try again later or call us.")
        elif form.is_valid():
            d = form.cleaned_data
            service = services_qs.filter(slug=d["service"]).first()
            product = Product.objects.published().filter(Q(name=d.get("product")) | Q(slug=d.get("product"))).first()
            kind = {"freight": Enquiry.FREIGHT, "product-inquiry": Enquiry.PRODUCT,
                    "full-build": Enquiry.BUILD}.get(d["service"], Enquiry.QUOTE)
            label = dict(form.fields["service"].choices).get(d["service"], "")
            try:
                enquiry = create_enquiry(kind=kind, user=request.user, source_page=request.path,
                                         vehicle_photos=d["vehicle_photos"], reference_photos=d["reference_photos"],
                                         data={"name": d["name"], "email": d["email"], "phone": d["phone"],
                                               "service": service, "service_label": label, "product": product,
                                               "vehicle_make": d["vehicle_make"], "vehicle_model": d["vehicle_model"],
                                               "vehicle_year": d["vehicle_year"], "budget": d["budget"],
                                               "preferred_date": d["preferred_date"],
                                               "requested_modifications": d["requested_modifications"]})
            except ValidationError as e:
                form.add_error("vehicle_photos", e.messages[0])
            else:
                return redirect(reverse("storefront:enquiry_thanks") + f"?ref={enquiry.reference}")
    return render(request, "storefront/quote.html", {"form": form, "services": services_qs})


def customise(request):
    """The 4-step 'Customise My Car' builder from the original site."""
    if request.method == "POST":
        p = request.POST
        errors = []
        if p.get("_honey") or p.get("website"):
            errors.append("Invalid submission.")
        if not _enquiry_rate_ok(request):
            errors.append("Too many requests from your connection. Please try again later.")
        name, email = p.get("name", "").strip()[:120], p.get("email", "").strip()[:254]
        if not name or "@" not in email:
            errors.append("Please enter your name and a valid email.")
        if not p.get("Make") or not p.get("Model"):
            errors.append("Please tell us your car's make and model.")
        photos = request.FILES.getlist("photos")[:6]
        if not errors:
            style = "\n".join(f"{k}: {p.get(k)}" for k in ("Finish", "Lighting Colour") if p.get(k))
            try:
                enquiry = create_enquiry(kind=Enquiry.BUILD, user=request.user, source_page=request.path,
                                         vehicle_photos=photos, data={
                                             "name": name, "email": email, "phone": p.get("phone", "")[:40],
                                             "preferred_contact": p.get("Preferred Contact", "")[:30],
                                             "vehicle_make": p.get("Make", "")[:60], "vehicle_model": p.get("Model", "")[:80],
                                             "vehicle_year": "".join(c for c in p.get("Year", "") if c.isdigit())[:4],
                                             "vehicle_variant": p.get("Variant", "")[:80],
                                             "requested_modifications": p.get("Upgrades", "")[:2000],
                                             "style_preferences": style, "budget": p.get("Budget", "")[:40],
                                             "message": p.get("Notes", "")[:5000], "service_label": "Customise My Car"})
            except ValidationError as e:
                errors.append(e.messages[0])
            else:
                return redirect(reverse("storefront:enquiry_thanks") + f"?ref={enquiry.reference}")
        for e in errors:
            messages.error(request, e)
    return render(request, "storefront/customise.html", {
        "makes": Make.objects.filter(is_active=True), "cz_groups": CZ_GROUPS, "cz_chips": CZ_CHIPS})


CZ_GROUPS = [
    ("Lighting", [
        ("ambient", "Ambient Lighting", "Footwells, doors, dash, app-controlled"),
        ("starlight", "Starlight Door Strips", "Fibre-optic starlight trims"),
        ("drl", "RGB DRL Headlights", "Colour-changing daytime lights"),
        ("spotlights", "Spotlights & Light Bars", "Bonnet, roof or bumper mount"),
    ]),
    ("Body Kit & Styling", [
        ("lip", "Front Lip / Splitter", "Lower, wider front stance"),
        ("spoiler", "Rear Spoiler", "Boot or tailgate spoiler"),
        ("diffuser", "Rear Diffuser", "Sharper rear end, tip options"),
        ("grille", "Grille Upgrade", "GT, mesh or blacked-out"),
        ("skirts", "Side Skirts", "Complete the kit side profile"),
    ]),
    ("Finishing Touches", [
        ("decals", "Decals & Stripes", "Custom-cut vinyl graphics"),
        ("calipers", "Caliper Painting", "Any colour, heat-resistant"),
        ("exhaust", "Exhaust System", "Cat-back or full system"),
    ]),
]
CZ_CHIPS = [
    ("Body kit finish", "Finish", ["Gloss Black", "Carbon Look", "Colour-Matched", "Chrome / Silver", "Not Sure"]),
    ("Lighting colour", "Lighting Colour", ["Full RGB (app-controlled)", "Single Colour", "Match My Interior", "Not Sure"]),
    ("Budget (AUD)", "Budget", ["Under $500", "$500 – $1,000", "$1,000 – $2,500", "$2,500+", "Not Sure"]),
]


def enquiry_thanks(request):
    return render(request, "storefront/enquiry_thanks.html", {"ref": request.GET.get("ref", "")[:16]})


@require_POST
def newsletter(request):
    form = NewsletterForm(request.POST)
    if not ratelimit.request_allowed(request, "newsletter", 5, 3600):
        messages.error(request, "Too many attempts. Please try again later.")
    elif form.is_valid():
        NewsletterSubscriber.objects.update_or_create(
            email=form.cleaned_data["email"].lower(),
            defaults={"is_active": True, "source": "footer", "consent_text": form.fields["consent"].label})
        messages.success(request, "Thanks — you're on the list.")
    else:
        messages.error(request, "Please enter a valid email and tick the consent box.")
    return redirect(request.POST.get("next") if (request.POST.get("next") or "").startswith("/") else "/")


# ------------------------------------------------------------------ cart
def _cart_payload(request, cart):
    lines, problems = pricing.build_lines(cart) if cart else ([], [])
    totals = pricing.calculate(lines, discount=cart.discount if cart else None)
    return {
        "count": totals.item_count,
        "subtotal": str(totals.subtotal), "discount": str(totals.discount_total), "total": str(totals.total),
        "discount_code": totals.discount.code if totals.discount else "",
        "discount_error": totals.discount_error,
        "problems": problems,
        "lines": [{
            "id": l.item_id, "name": l.product.name, "variant": l.variant.name, "qty": l.quantity,
            "unit_price": str(l.unit_price), "line_total": str(l.subtotal), "url": l.product.get_absolute_url(),
            "image": l.product.primary_image.asset.thumb_url if l.product.primary_image else "",
            "max": 50,
        } for l in lines],
    }


def cart_view(request):
    cart = cart_service.get_cart(request)
    lines, problems = pricing.build_lines(cart) if cart else ([], [])
    totals = pricing.calculate(lines, discount=cart.discount if cart else None)
    for p in problems:
        messages.warning(request, p)
    return render(request, "storefront/cart.html", {"cart": cart, "totals": totals})


def cart_json(request):
    return JsonResponse(_cart_payload(request, cart_service.get_cart(request)))


def _respond(request, ok, message=""):
    wants_json = request.headers.get("Accept", "").startswith("application/json")
    cart = cart_service.get_cart(request)
    if wants_json:
        data = _cart_payload(request, cart)
        data.update(ok=ok, message=message)
        return JsonResponse(data, status=200 if ok else 400)
    (messages.success if ok else messages.error)(request, message)
    nxt = request.POST.get("next", "")
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else reverse("storefront:cart"))


@require_POST
def cart_add(request):
    cart = cart_service.get_cart(request, create=True)
    try:
        qty = int(request.POST.get("quantity", 1))
        item = cart_service.add_item(cart, request.POST.get("variant"), qty, request.POST.get("vehicle_note", ""))
    except (cart_service.CartError, ValueError, TypeError) as e:
        return _respond(request, False, str(e) if isinstance(e, cart_service.CartError) else "Invalid quantity.")
    return _respond(request, True, f"Added {item.variant} to your cart.")


@require_POST
def cart_update(request):
    cart = cart_service.get_cart(request)
    if cart is None:
        return _respond(request, False, "Your cart is empty.")
    try:
        cart_service.set_quantity(cart, request.POST.get("item"), int(request.POST.get("quantity", 1)))
    except (cart_service.CartError, ValueError, TypeError) as e:
        return _respond(request, False, str(e) if isinstance(e, cart_service.CartError) else "Invalid quantity.")
    return _respond(request, True, "Cart updated.")


@require_POST
def cart_remove(request):
    cart = cart_service.get_cart(request)
    if cart:
        cart_service.remove_item(cart, request.POST.get("item"))
    return _respond(request, True, "Item removed.")


@require_POST
def cart_discount(request):
    cart = cart_service.get_cart(request)
    if cart is None:
        return _respond(request, False, "Your cart is empty.")
    if request.POST.get("remove"):
        cart.discount = None
        cart.save(update_fields=["discount", "updated_at"])
        return _respond(request, True, "Discount removed.")
    if not ratelimit.request_allowed(request, "discount", 20, 600):
        return _respond(request, False, "Too many attempts. Please wait a few minutes.")
    code = request.POST.get("code", "")
    lines, _ = pricing.build_lines(cart)
    d = pricing.find_discount(code)
    try:
        pricing.validate_discount(d, lines, sum((l.subtotal for l in lines), pricing.ZERO),
                                  email=request.user.email if request.user.is_authenticated else None,
                                  user=request.user)
    except pricing.DiscountError as e:
        return _respond(request, False, str(e))
    cart.discount = d
    cart.save(update_fields=["discount", "updated_at"])
    return _respond(request, True, f"Code {d.code} applied.")


# ------------------------------------------------------------------ checkout
def checkout(request):
    cart = cart_service.get_cart(request)
    if cart is None or not cart.items.exists():
        messages.info(request, "Your cart is empty.")
        return redirect("storefront:cart")
    lines, problems = pricing.build_lines(cart)
    for p in problems:
        messages.warning(request, p)
    if not lines:
        return redirect("storefront:cart")

    user = request.user if request.user.is_authenticated else None
    initial = {"billing_same": True}
    if user:
        initial.update(email=user.email, first_name=user.first_name, last_name=user.last_name, phone=user.phone)
        addr = user.addresses.filter(is_default=True).first() or user.addresses.first()
        if addr:
            initial.update(shipping_name=addr.full_name, shipping_line1=addr.line1, shipping_line2=addr.line2,
                           shipping_suburb=addr.suburb, shipping_state=addr.state, shipping_postcode=addr.postcode,
                           shipping_company=addr.company)
        v = user.vehicles.select_related("make", "model").first()
        if v:
            initial["vehicle_details"] = str(v)

    post = request.POST if request.method == "POST" else None
    state = (post or {}).get("shipping_state") or initial.get("shipping_state")
    postcode = (post or {}).get("shipping_postcode") or initial.get("shipping_postcode")
    method_id = (post or {}).get("shipping_method_id")
    totals = pricing.calculate(lines, discount=cart.discount, email=(post or {}).get("email") or initial.get("email"),
                               user=user, state=state, postcode=postcode, shipping_method_id=method_id)
    selected = totals.shipping_option or (totals.shipping_options[0] if totals.shipping_options else None)
    needs_address = bool(selected and selected.method.needs_address)
    form = CheckoutForm(post, initial=initial, needs_address=needs_address)

    if post is not None:
        if not ratelimit.request_allowed(request, "checkout", 20, 600):
            messages.error(request, "Too many checkout attempts. Please wait a few minutes.")
        elif form.is_valid():
            try:
                order = place_order(cart, form.cleaned_data, user=user)
                payment = stripe_service.create_checkout_session(order)
            except CheckoutError as e:
                messages.error(request, str(e))
            except stripe_service.PaymentConfigError as e:
                logger.warning("Checkout blocked: %s", e)
                messages.error(request, "Online payment isn't available yet. Your items are saved — please "
                                        "contact us to complete your order.")
            except Exception:
                logger.exception("Checkout failed")
                messages.error(request, "We couldn't start payment. Nothing has been charged — please try again.")
            else:
                request.session["last_order"] = str(order.public_token)
                return redirect(payment.checkout_url)

    return render(request, "storefront/checkout.html", {
        "form": form, "totals": totals, "selected": selected, "needs_address": needs_address,
        "needs_vehicle": any(l.product.requires_fitment_confirmation for l in lines),
        "needs_install": any(l.product.purchase_type in pricing.INSTALL_TYPES for l in lines),
        "payments_ready": stripe_service.is_configured(),
        "terms_page": Page.objects.published().filter(slug="terms").first(),
    })


@require_POST
def checkout_quote(request):
    """Live recalculation for the checkout summary when address/method changes."""
    cart = cart_service.get_cart(request)
    if cart is None:
        return JsonResponse({"error": "empty"}, status=400)
    lines, _ = pricing.build_lines(cart)
    t = pricing.calculate(lines, discount=cart.discount, email=request.POST.get("email"),
                          user=request.user, state=request.POST.get("state"), postcode=request.POST.get("postcode"),
                          shipping_method_id=request.POST.get("method"))
    return JsonResponse({
        "subtotal": str(t.subtotal), "discount": str(t.discount_total), "shipping": str(t.shipping_total),
        "tax": str(t.tax_total), "total": str(t.total), "discount_error": t.discount_error,
        "options": [{"id": o.id, "name": o.method.name, "kind": o.method.kind, "cost": str(o.cost), "note": o.note,
                     "eta": o.method.estimated_days, "description": o.method.description,
                     "needs_address": o.method.needs_address} for o in t.shipping_options],
        "selected": t.shipping_option.id if t.shipping_option else None,
    })


def _order_for_token(request, token):
    order = get_object_or_404(Order, public_token=token)
    return order


def checkout_complete(request, token):
    order = _order_for_token(request, token)
    return render(request, "storefront/checkout_complete.html", {"order": order})


def checkout_cancelled(request, token):
    order = _order_for_token(request, token)
    return render(request, "storefront/checkout_cancelled.html", {"order": order})


def order_status_json(request, token):
    order = _order_for_token(request, token)
    return JsonResponse({"payment_status": order.payment_status, "status": order.status,
                         "status_label": order.get_status_display()})


# ------------------------------------------------------------------ order tracking / quotes
def order_track(request):
    form = OrderLookupForm(request.POST or None)
    if request.method == "POST":
        if not ratelimit.request_allowed(request, "order_lookup", 10, 600):
            messages.error(request, "Too many attempts. Please wait a few minutes.")
        elif form.is_valid():
            order = Order.objects.filter(number__iexact=form.cleaned_data["number"].strip(),
                                         email__iexact=form.cleaned_data["email"].strip()).first()
            if order:
                return redirect(order.get_absolute_url())
            messages.error(request, "We couldn't find an order with those details.")
    return render(request, "storefront/order_track.html", {"form": form})


def order_status(request, token):
    order = get_object_or_404(Order.objects.prefetch_related("items", "events", "shipments"), public_token=token)
    events = [e for e in order.events.all() if e.customer_visible]
    return render(request, "storefront/order_status.html", {"order": order, "events": events})


@require_POST
def order_pay(request, token):
    """Customer-initiated payment for an unpaid order (e.g. one created from an accepted quote)."""
    order = get_object_or_404(Order, public_token=token)
    if order.is_paid or order.status != Order.PENDING_PAYMENT:
        messages.info(request, "This order doesn't need payment.")
        return redirect(order.get_absolute_url())
    try:
        payment = stripe_service.create_checkout_session(order)
    except stripe_service.PaymentConfigError:
        messages.error(request, "Online payment isn't available yet. Please contact us to pay.")
        return redirect(order.get_absolute_url())
    except Exception:
        logger.exception("Pay link failed")
        messages.error(request, "We couldn't start payment. Nothing has been charged — please try again.")
        return redirect(order.get_absolute_url())
    return redirect(payment.checkout_url)


def quote_view(request, token):
    q = get_object_or_404(Quote.objects.prefetch_related("items"), public_token=token)
    if q.status == Quote.DRAFT:
        raise Http404
    if request.method == "POST" and q.status == Quote.SENT:
        action = request.POST.get("action")
        from apps.services.quotes import respond_to_quote
        respond_to_quote(q, accepted=action == "accept", request=request)
        messages.success(request, "Thanks — we've recorded your response." if action != "accept"
                         else "Quote accepted. We'll be in touch to schedule your build.")
        return redirect(q.get_absolute_url())
    return render(request, "storefront/quote_view.html", {"quote": q})


# ------------------------------------------------------------------ SEO
def robots_txt(request):
    lines = ["User-agent: *"]
    if settings.ENVIRONMENT != "production":
        lines.append("Disallow: /")
    else:
        lines += ["Disallow: /dashboard/", "Disallow: /account/", "Disallow: /cart/", "Disallow: /checkout/",
                  "Disallow: /api/", "Disallow: /orders/", "Disallow: /quotes/", "Disallow: /django-admin/",
                  f"Sitemap: {settings.SITE_URL}/sitemap.xml"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


def error_404(request, exception=None):
    return render(request, "404.html", status=404)


def error_500(request):
    return render(request, "500.html", status=500)
