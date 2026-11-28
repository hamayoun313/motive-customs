import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string, select_template

from apps.core.models import BusinessSettings

from .models import EmailLog

logger = logging.getLogger(__name__)


def send(template, to, subject, context=None, related=None):
    business = BusinessSettings.load()
    log = EmailLog.objects.create(
        template=template, to=to or "", subject=subject[:200], backend=settings.EMAIL_BACKEND.rsplit(".", 1)[-1],
        related_type=related.__class__.__name__ if related is not None else "",
        related_id=str(getattr(related, "pk", "")) if related is not None else "",
    )
    if not to:
        log.status = EmailLog.SKIPPED
        log.save(update_fields=["status"])
        return log
    ctx = {"business": business, "SITE_URL": settings.SITE_URL, "subject": subject, **(context or {})}
    try:
        text = render_to_string(f"emails/{template}.txt", ctx).strip() + "\n"
        html = select_template([f"emails/{template}.html", "emails/_layout.html"]).render({**ctx, "text_body": text})
        msg = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL, [to],
                                     reply_to=[business.email] if business.email else None)
        msg.attach_alternative(html, "text/html")
        msg.send(fail_silently=False)
        log.status = EmailLog.HANDED_OFF
    except Exception as e:
        logger.exception("Email %s to %s failed", template, to)
        log.status = EmailLog.FAILED
        log.error = str(e)[:2000]
    log.save(update_fields=["status", "error"])
    return log


def staff_address():
    b = BusinessSettings.load()
    return b.orders_notification_email or b.email


def order_paid(order):
    send("order_confirmation", order.email, f"Order {order.number} confirmed — Motive Customs",
         {"order": order}, order)
    send("staff_new_order", staff_address(), f"New paid order {order.number} — ${order.total}", {"order": order}, order)
    low = []
    for item in order.items.select_related("variant__product"):
        v = item.variant
        if v and v.product.track_inventory and v.is_low_stock:
            low.append(v)
    if low and BusinessSettings.load().low_stock_alerts:
        send("staff_low_stock", staff_address(), "Low stock alert — Motive Customs", {"variants": low})


def payment_failed(order):
    send("payment_failed", order.email, f"Payment unsuccessful for order {order.number}", {"order": order}, order)


def order_status(order, template):
    subjects = {
        "order_shipped": f"Your order {order.number} has shipped",
        "order_delivered": f"Your order {order.number} has been delivered",
        "order_ready": f"Your order {order.number} is ready",
        "order_cancelled": f"Order {order.number} cancelled",
    }
    send(template, order.email, subjects[template], {"order": order, "shipment": order.shipments.first()}, order)


def refund_confirmed(order, refund):
    send("refund_confirmation", order.email, f"Refund processed for order {order.number}",
         {"order": order, "refund": refund}, order)


def cart_reminder(cart, lines):
    return send("cart_reminder", cart.user.email, "You left items in your cart",
                {"user": cart.user, "lines": lines}, cart)


def enquiry_received(enquiry):
    send("enquiry_received", enquiry.email, f"We've received your request ({enquiry.reference})",
         {"enquiry": enquiry}, enquiry)
    send("staff_new_enquiry", staff_address(), f"New {enquiry.get_kind_display().lower()}: {enquiry.name}",
         {"enquiry": enquiry}, enquiry)


def quote_sent(quote):
    return send("quote_delivery", quote.customer_email, f"Your Motive Customs quote {quote.number}",
                {"quote": quote}, quote)


def appointment_confirmed(enquiry):
    return send("appointment_confirmation", enquiry.email, "Your Motive Customs appointment is booked",
                {"enquiry": enquiry}, enquiry)


def welcome(user, verify_path=""):
    return send("account_welcome", user.email, "Welcome to Motive Customs",
                {"user": user, "verify_path": verify_path}, user)
