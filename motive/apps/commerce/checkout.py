import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.catalog.models import Product
from apps.core.models import BusinessSettings
from apps.inventory import services as inventory

from . import pricing
from .models import Discount, DiscountRedemption, Order, OrderEvent, OrderItem, ShippingMethod
from .orders import add_event, expire_order


class CheckoutError(Exception):
    pass


def fingerprint(cart, data, totals):
    parts = [str(cart.token), data["email"].lower(), str(data.get("shipping_method_id")),
             totals.discount.code if totals.discount else "", str(totals.total),
             data.get("shipping_postcode", ""), data.get("shipping_line1", "")]
    parts += [f"{l.variant.pk}x{l.quantity}" for l in totals.lines]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:40]


def place_order(cart, data, user=None):
    """Create (or reuse) a pending order for this cart and reserve its stock.

    `data` is cleaned checkout form data. Prices come only from the database.
    """
    business = BusinessSettings.load()
    if not business.store_open:
        raise CheckoutError("Online checkout is paused right now. Please contact us to order.")
    inventory.expire_stale_reservations()

    lines, problems = pricing.build_lines(cart)
    if problems:
        raise CheckoutError(" ".join(problems))
    if not lines:
        raise CheckoutError("Your cart is empty.")
    unconfirmed = [l for l in lines if l.product.requires_fitment_confirmation and not l.vehicle_note]
    if unconfirmed and not data.get("vehicle_details"):
        raise CheckoutError("Please tell us your vehicle so we can confirm fitment for: "
                            + ", ".join(l.product.name for l in unconfirmed))

    state = data.get("shipping_state") or data.get("billing_state")
    postcode = data.get("shipping_postcode") or data.get("billing_postcode")
    try:
        totals = pricing.calculate(lines, discount=cart.discount, email=data["email"], user=user, state=state,
                                   postcode=postcode, shipping_method_id=data.get("shipping_method_id"),
                                   business=business, strict_discount=True)
    except pricing.DiscountError as e:
        raise CheckoutError(str(e))
    if totals.shipping_option is None:
        raise CheckoutError("Please choose an available delivery option.")
    if totals.total <= 0:
        raise CheckoutError("Order total must be greater than zero.")

    key = fingerprint(cart, data, totals)
    existing = Order.objects.filter(checkout_key=key).first()
    if existing:
        if existing.is_paid:
            raise CheckoutError("This order has already been paid.")
        if existing.status == Order.PENDING_PAYMENT and existing.payment_status != Order.PAY_EXPIRED:
            return existing

    # A changed checkout replaces any earlier unpaid order for the same cart.
    for stale in Order.objects.filter(cart=cart, status=Order.PENDING_PAYMENT,
                                      payment_status__in=[Order.PAY_UNPAID, Order.PAY_FAILED]):
        expire_order(stale, reason="Replaced by an updated checkout")

    method = totals.shipping_option.method
    fulfilment = {ShippingMethod.PICKUP: Order.PICKUP, ShippingMethod.INSTALL: Order.INSTALL}.get(method.kind, Order.SHIP)
    expires = timezone.now() + timedelta(minutes=settings.CHECKOUT_RESERVATION_MINUTES + 5)

    try:
        with transaction.atomic():
            if totals.discount:
                # Lock the discount row so usage limits can't be exceeded by concurrent checkouts.
                d = Discount.objects.select_for_update().get(pk=totals.discount.pk)
                pricing.validate_discount(d, lines, totals.subtotal, email=data["email"], user=user)
            order = Order.objects.create(
                checkout_key=key, user=user if user and user.is_authenticated else None, cart=cart,
                email=data["email"].lower(), phone=data.get("phone", ""),
                first_name=data["first_name"], last_name=data["last_name"],
                marketing_consent=bool(data.get("marketing_consent")),
                billing_line1=data.get("billing_line1", ""), billing_line2=data.get("billing_line2", ""),
                billing_suburb=data.get("billing_suburb", ""), billing_state=data.get("billing_state", ""),
                billing_postcode=data.get("billing_postcode", ""),
                fulfilment_method=fulfilment,
                shipping_name=data.get("shipping_name", "") if fulfilment == Order.SHIP else "",
                shipping_company=data.get("shipping_company", "") if fulfilment == Order.SHIP else "",
                shipping_line1=data.get("shipping_line1", "") if fulfilment == Order.SHIP else "",
                shipping_line2=data.get("shipping_line2", "") if fulfilment == Order.SHIP else "",
                shipping_suburb=data.get("shipping_suburb", "") if fulfilment == Order.SHIP else "",
                shipping_state=data.get("shipping_state", "") if fulfilment == Order.SHIP else "",
                shipping_postcode=data.get("shipping_postcode", "") if fulfilment == Order.SHIP else "",
                shipping_method=method, shipping_method_name=method.name,
                subtotal=totals.subtotal, discount_total=totals.discount_total,
                shipping_total=totals.shipping_total, tax_total=totals.tax_total, total=totals.total,
                discount=totals.discount, discount_code=totals.discount.code if totals.discount else "",
                gst_registered=business.gst_registered, prices_include_gst=business.prices_include_gst,
                customer_note=data.get("customer_note", ""), vehicle_details=data.get("vehicle_details", ""),
                installation_request=data.get("installation_request", ""),
                preferred_install_date=data.get("preferred_install_date"),
                reservation_expires_at=expires,
            )
            for l in lines:
                p = l.product
                img = p.primary_image
                OrderItem.objects.create(
                    order=order, product=p, variant=l.variant, product_name=p.name, variant_name=l.variant.name,
                    sku=l.variant.sku, description=p.short_description[:300], image_url=img.url if img else "",
                    purchase_type=p.purchase_type, tax_class=p.tax_class, unit_price=l.unit_price,
                    quantity=l.quantity, line_subtotal=l.subtotal, discount_amount=l.discount,
                    line_total=l.total, tax_amount=l.tax, vehicle_note=l.vehicle_note or data.get("vehicle_details", ""),
                    fitment_confirmation_required=p.requires_fitment_confirmation,
                )
            if totals.discount:
                DiscountRedemption.objects.create(discount=totals.discount, order=order, email=order.email,
                                                  amount=totals.discount_total)
            order.refresh_from_db()
            inventory.reserve_order(order, expires)
            add_event(order, OrderEvent.STATUS, "Order created, awaiting payment.", to_status=Order.PENDING_PAYMENT,
                      customer_visible=True)
            if any(l.product.requires_fitment_confirmation for l in lines):
                add_event(order, OrderEvent.SYSTEM, "Contains items that need fitment confirmation before "
                          "fulfilment.")
    except inventory.InsufficientStock as e:
        raise CheckoutError(f"Sorry — only {e.available} of “{e.variant}” left. Please update your cart.")
    except IntegrityError:
        existing = Order.objects.filter(checkout_key=key).first()
        if existing:
            return existing
        raise
    return order


PURCHASE_NOTES = {
    Product.INSTALLED: "Supplied & installed at our workshop — we'll contact you to book your fitting.",
    Product.SERVICE: "Installation service — we'll contact you to book a time.",
    Product.MADE_TO_ORDER: "Made to order after purchase.",
    Product.SPECIAL_ORDER: "Special order — sourced after purchase.",
}
