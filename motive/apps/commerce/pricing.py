"""Server-side pricing. The browser never supplies prices; everything is recomputed here.

Definitions used across the platform (see ARCHITECTURE.md):
  subtotal        sum of unit price × quantity, before discounts
  discount_total  discount applied to merchandise
  shipping_total  delivery charge (after any free-shipping promotion)
  tax_total       GST component (included in total when prices include GST)
  total           amount charged to the customer
"""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Q
from django.utils import timezone

from apps.catalog.models import Product
from apps.core.models import BusinessSettings

from .models import Discount, DiscountRedemption, Order, ShippingMethod, ShippingZone

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
INSTALL_TYPES = (Product.INSTALLED, Product.SERVICE)


def q(amount):
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def gst_component(amount, business):
    """GST contained in a GST-inclusive amount (1/11th at 10%)."""
    rate = business.gst_rate
    return q(Decimal(amount) * rate / (1 + rate))


class PricingError(Exception):
    pass


class DiscountError(PricingError):
    pass


@dataclass
class Line:
    variant: object
    quantity: int
    unit_price: Decimal
    vehicle_note: str = ""
    discount: Decimal = ZERO
    tax: Decimal = ZERO
    item_id: int = None

    @property
    def product(self):
        return self.variant.product

    @property
    def subtotal(self):
        return q(self.unit_price * self.quantity)

    @property
    def total(self):
        return self.subtotal - self.discount


@dataclass
class ShippingOption:
    method: ShippingMethod
    cost: Decimal
    note: str = ""

    @property
    def id(self):
        return self.method.pk


@dataclass
class Totals:
    lines: list
    subtotal: Decimal = ZERO
    discount_total: Decimal = ZERO
    shipping_total: Decimal = ZERO
    tax_total: Decimal = ZERO
    total: Decimal = ZERO
    discount: Discount = None
    discount_error: str = ""
    free_shipping: bool = False
    shipping_option: ShippingOption = None
    shipping_options: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    gst_registered: bool = False
    prices_include_gst: bool = True

    @property
    def requires_install(self):
        return any(l.product.purchase_type in INSTALL_TYPES for l in self.lines)

    @property
    def has_oversized(self):
        return any(l.product.is_oversized for l in self.lines)

    @property
    def weight_kg(self):
        return sum(((l.variant.effective_weight or ZERO) * l.quantity for l in self.lines), Decimal("0"))

    @property
    def needs_fitment_confirmation(self):
        return [l for l in self.lines if l.product.requires_fitment_confirmation]

    @property
    def item_count(self):
        return sum(l.quantity for l in self.lines)


# ------------------------------------------------------------------ discounts
def find_discount(code):
    code = (code or "").strip().upper()
    if not code:
        return None
    return Discount.objects.filter(code=code).prefetch_related("products", "categories").first()


def eligible_lines(discount, lines):
    out = []
    product_ids = set(discount.products.values_list("pk", flat=True)) if discount.scope == Discount.SCOPE_PRODUCTS else set()
    category_ids = set(discount.categories.values_list("pk", flat=True)) if discount.scope == Discount.SCOPE_CATEGORIES else set()
    for l in lines:
        if discount.exclude_sale_items and l.unit_price < (l.variant.regular_price or l.unit_price):
            continue
        if discount.scope == Discount.SCOPE_PRODUCTS and l.product.pk not in product_ids:
            continue
        if discount.scope == Discount.SCOPE_CATEGORIES and l.product.category_id not in category_ids:
            continue
        out.append(l)
    return out


def validate_discount(discount, lines, subtotal, email=None, user=None):
    if discount is None:
        raise DiscountError("That discount code isn't valid.")
    now = timezone.now()
    if not discount.is_active:
        raise DiscountError("That discount code isn't active.")
    if discount.starts_at and discount.starts_at > now:
        raise DiscountError("That discount code isn't active yet.")
    if discount.ends_at and discount.ends_at <= now:
        raise DiscountError("That discount code has expired.")
    if discount.usage_limit is not None and discount.redemptions.count() >= discount.usage_limit:
        raise DiscountError("That discount code has reached its usage limit.")
    if discount.min_subtotal and subtotal < discount.min_subtotal:
        raise DiscountError(f"Spend at least ${discount.min_subtotal:,.2f} to use this code.")
    if discount.eligibility == Discount.ELIG_REGISTERED and not (user and user.is_authenticated):
        raise DiscountError("Sign in to use this discount code.")
    if discount.eligibility in (Discount.ELIG_FIRST_ORDER, Discount.ELIG_LIST) and not email:
        raise DiscountError("Enter your email at checkout to use this code.")
    if email:
        email = email.strip().lower()
        if discount.eligibility == Discount.ELIG_LIST:
            allowed = {e.strip().lower() for e in discount.eligible_emails.splitlines() if e.strip()}
            if email not in allowed:
                raise DiscountError("This discount code isn't available for your account.")
        if discount.eligibility == Discount.ELIG_FIRST_ORDER and Order.objects.filter(
                email__iexact=email, payment_status__in=[Order.PAY_PAID, Order.PAY_PARTIAL, Order.PAY_REFUNDED]).exists():
            raise DiscountError("This code is for first orders only.")
        if discount.per_customer_limit is not None and DiscountRedemption.objects.filter(
                discount=discount, email__iexact=email).count() >= discount.per_customer_limit:
            raise DiscountError("You've already used this discount code.")
    if discount.kind != Discount.FREE_SHIPPING and not eligible_lines(discount, lines):
        raise DiscountError("This code doesn't apply to the items in your cart.")


def apply_discount(discount, lines):
    """Distribute the discount across eligible lines. Returns total discount."""
    if discount.kind == Discount.FREE_SHIPPING:
        return ZERO
    targets = eligible_lines(discount, lines)
    base = sum((l.subtotal for l in targets), ZERO)
    if base <= 0:
        return ZERO
    if discount.kind == Discount.PERCENT:
        total = q(base * discount.value / Decimal("100"))
    else:
        total = min(q(discount.value), base)
    allocated = ZERO
    for i, l in enumerate(targets):
        share = total - allocated if i == len(targets) - 1 else q(total * l.subtotal / base)
        share = min(share, l.subtotal)
        l.discount = share
        allocated += share
    return allocated


# ------------------------------------------------------------------ shipping
def shipping_options(totals, state=None, postcode=None, business=None):
    business = business or BusinessSettings.load()
    merch = totals.subtotal - totals.discount_total
    weight = totals.weight_kg
    zone_ids = [z.pk for z in ShippingZone.objects.filter(is_active=True) if not state or z.matches(state, postcode)]
    methods = ShippingMethod.objects.filter(is_active=True).filter(Q(zone__isnull=True) | Q(zone_id__in=zone_ids))
    options = []
    for m in methods:
        if m.kind == ShippingMethod.PICKUP and not business.local_pickup_enabled:
            continue
        if totals.requires_install and m.kind != ShippingMethod.INSTALL:
            continue
        if not totals.requires_install and m.kind == ShippingMethod.INSTALL:
            continue
        if totals.has_oversized and m.kind in (ShippingMethod.STANDARD, ShippingMethod.EXPRESS) and not m.allows_oversized:
            continue
        if m.min_subtotal is not None and merch < m.min_subtotal:
            continue
        if m.max_subtotal is not None and merch > m.max_subtotal:
            continue
        if m.max_weight_kg is not None and weight > m.max_weight_kg:
            continue
        cost = q(m.base_rate + m.per_kg_rate * weight)
        note = ""
        if m.free_over is not None and merch >= m.free_over:
            cost, note = ZERO, "Free over ${:,.0f}".format(m.free_over)
        if totals.free_shipping and m.needs_address and m.kind != ShippingMethod.FREIGHT:
            cost, note = ZERO, "Free shipping promotion"
        if m.kind == ShippingMethod.FREIGHT:
            note = note or "Freight is confirmed with you before dispatch"
        options.append(ShippingOption(method=m, cost=cost, note=note))
    return options


# ------------------------------------------------------------------ totals
def build_lines(cart):
    lines, problems = [], []
    for item in cart.items.select_related("variant__product__category").prefetch_related(
            "variant__product__fitments", "variant__product__images__asset", "variant__product__variants"):
        v = item.variant
        p = v.product
        if not p.is_live or not v.is_active:
            problems.append(f"“{p.name}” is no longer available and was skipped.")
            continue
        if not p.is_purchasable_online or v.unit_price is None:
            problems.append(f"“{p.name}” needs a quote and can't be bought online.")
            continue
        lines.append(Line(variant=v, quantity=item.quantity, unit_price=v.unit_price, vehicle_note=item.vehicle_note,
                          item_id=item.pk))
    return lines, problems


def calculate(lines, *, discount=None, discount_code=None, email=None, user=None, state=None, postcode=None,
              shipping_method_id=None, business=None, strict_discount=False):
    business = business or BusinessSettings.load()
    t = Totals(lines=lines, gst_registered=business.gst_registered, prices_include_gst=business.prices_include_gst)
    t.subtotal = sum((l.subtotal for l in lines), ZERO)

    if discount is None and discount_code:
        discount = find_discount(discount_code)
        if discount is None:
            t.discount_error = "That discount code isn't valid."
    if discount is not None:
        try:
            validate_discount(discount, lines, t.subtotal, email=email, user=user)
            t.discount = discount
            t.discount_total = apply_discount(discount, lines)
            t.free_shipping = discount.kind == Discount.FREE_SHIPPING
        except DiscountError as e:
            if strict_discount:
                raise
            t.discount_error = str(e)
            for l in lines:
                l.discount = ZERO

    t.shipping_options = shipping_options(t, state, postcode, business)
    if shipping_method_id:
        t.shipping_option = next((o for o in t.shipping_options if str(o.id) == str(shipping_method_id)), None)
        if t.shipping_option is None:
            t.problems.append("Please choose an available delivery option.")
    t.shipping_total = t.shipping_option.cost if t.shipping_option else ZERO

    # GST
    if business.gst_registered:
        rate = business.gst_rate
        for l in lines:
            if l.product.tax_class == Product.TAXABLE:
                l.tax = gst_component(l.total, business) if business.prices_include_gst else q(l.total * rate)
        ship_tax = ZERO
        if t.shipping_option and t.shipping_option.method.taxable:
            ship_tax = gst_component(t.shipping_total, business) if business.prices_include_gst else q(t.shipping_total * rate)
        t.tax_total = sum((l.tax for l in lines), ZERO) + ship_tax

    t.total = t.subtotal - t.discount_total + t.shipping_total
    if business.gst_registered and not business.prices_include_gst:
        t.total += t.tax_total
    t.total = max(q(t.total), ZERO)
    return t
