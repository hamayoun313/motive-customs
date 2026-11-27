from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.core import audit

from .models import Enquiry, Quote


@transaction.atomic
def send_quote(quote, *, actor=None, request=None):
    from apps.notifications import emails

    if not quote.items.exists():
        raise ValueError("Add at least one line item before sending.")
    quote.recalculate()
    quote.status = Quote.SENT
    quote.sent_at = timezone.now()
    quote.save(update_fields=["status", "sent_at", "updated_at"])
    if quote.enquiry and quote.enquiry.status in Enquiry.OPEN_STATUSES:
        quote.enquiry.status = Enquiry.SENT
        quote.enquiry.save(update_fields=["status", "updated_at"])
    audit.log("quote.sent", request=request, actor=actor, target=quote, summary=f"{quote.number} sent to {quote.customer_email}")
    log_holder = {}
    transaction.on_commit(lambda: log_holder.setdefault("log", emails.quote_sent(quote)))
    return quote


@transaction.atomic
def respond_to_quote(quote, *, accepted, request=None):
    quote = Quote.objects.select_for_update().get(pk=quote.pk)
    if quote.status != Quote.SENT:
        return quote
    quote.status = Quote.ACCEPTED if accepted else Quote.DECLINED
    quote.responded_at = timezone.now()
    quote.save(update_fields=["status", "responded_at", "updated_at"])
    if quote.enquiry:
        quote.enquiry.status = Enquiry.ACCEPTED if accepted else Enquiry.DECLINED
        quote.enquiry.save(update_fields=["status", "updated_at"])
    audit.log("quote.accepted" if accepted else "quote.declined", request=request, actor=None, target=quote,
              summary=f"Customer {'accepted' if accepted else 'declined'} {quote.number}")
    return quote


def quote_from_enquiry(enquiry, actor=None):
    return Quote.objects.create(
        enquiry=enquiry, user=enquiry.user, customer_name=enquiry.name, customer_email=enquiry.email,
        customer_phone=enquiry.phone, vehicle=enquiry.vehicle_display, created_by=actor,
        valid_until=(timezone.now() + timedelta(days=30)).date(),
    )


@transaction.atomic
def convert_to_order(quote, *, actor=None, request=None):
    """Turn an accepted quote into an unpaid order the customer can pay via a secure link."""
    from apps.commerce.models import Order, OrderItem
    from apps.commerce.orders import add_event
    from apps.core.models import BusinessSettings

    quote = Quote.objects.select_for_update().get(pk=quote.pk)
    if quote.converted_order_id:
        return quote.converted_order
    if quote.status != Quote.ACCEPTED:
        raise ValueError("Only accepted quotes can be converted.")
    business = BusinessSettings.load()
    first, _, last = quote.customer_name.partition(" ")
    order = Order.objects.create(
        checkout_key=f"quote-{quote.pk}", user=quote.user, email=quote.customer_email, phone=quote.customer_phone,
        first_name=first or quote.customer_name, last_name=last, fulfilment_method=Order.INSTALL,
        shipping_method_name="Fitted at our workshop", subtotal=quote.subtotal, total=quote.total,
        tax_total=quote.tax_total, gst_registered=business.gst_registered,
        prices_include_gst=business.prices_include_gst, vehicle_details=quote.vehicle,
        customer_note=f"Created from quote {quote.number}",
    )
    for item in quote.items.all():
        whole = item.quantity == int(item.quantity) and item.quantity >= 1
        OrderItem.objects.create(
            order=order, product=item.product,
            product_name=item.description if whole else f"{item.description} ({item.quantity} × ${item.unit_price})",
            sku=item.product.sku if item.product else f"QUOTE-{quote.number}",
            purchase_type="service", tax_class="taxable",
            unit_price=item.unit_price if whole else item.line_total,
            quantity=int(item.quantity) if whole else 1,
            line_subtotal=item.line_total, line_total=item.line_total,
        )
    order.refresh_from_db()
    add_event(order, "system", f"Created from accepted quote {quote.number}.", actor=actor)
    quote.status = Quote.CONVERTED
    quote.converted_order = order
    quote.save(update_fields=["status", "converted_order", "updated_at"])
    audit.log("quote.converted", request=request, actor=actor, target=quote, summary=f"{quote.number} → {order.number}")
    return order
