import logging

from django.db import transaction
from django.utils import timezone

from apps.core import audit
from apps.inventory import services as inventory

from .models import Order, OrderEvent

logger = logging.getLogger(__name__)

CUSTOMER_EMAIL_STATUSES = {Order.SHIPPED: "order_shipped", Order.DELIVERED: "order_delivered",
                           Order.READY_FOR_PICKUP: "order_ready", Order.CANCELLED: "order_cancelled"}


def add_event(order, kind, message="", *, from_status="", to_status="", actor=None, customer_visible=False):
    return OrderEvent.objects.create(order=order, kind=kind, message=message, from_status=from_status,
                                     to_status=to_status, actor=actor, customer_visible=customer_visible)


@transaction.atomic
def mark_paid(order, *, payment=None):
    """Called once a verified webhook confirms payment. Idempotent."""
    from apps.notifications import emails

    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_status in (Order.PAY_PAID, Order.PAY_PARTIAL, Order.PAY_REFUNDED):
        return order, False
    was_cancelled = order.status == Order.CANCELLED
    order.payment_status = Order.PAY_PAID
    order.paid_at = timezone.now()
    shortfalls = inventory.commit_order(order)
    old = order.status
    if was_cancelled:
        # Payment arrived for an order we had already cancelled/expired: keep it visible for staff.
        order.status = Order.PAYMENT_CONFIRMED
        add_event(order, OrderEvent.SYSTEM, "Payment arrived after the order had expired. Check stock and "
                  "fulfil or refund.", actor=None)
    else:
        order.status = Order.AWAITING_STOCK if shortfalls else Order.PAYMENT_CONFIRMED
    order.save(update_fields=["payment_status", "paid_at", "status", "updated_at"])
    add_event(order, OrderEvent.PAYMENT, f"Payment of ${order.total} confirmed by Stripe.", customer_visible=True)
    add_event(order, OrderEvent.STATUS, from_status=old, to_status=order.status, customer_visible=True)
    for item, short in shortfalls:
        add_event(order, OrderEvent.SYSTEM, f"{short} × {item.product_name} on backorder.")
    if order.cart_id:
        from .models import Cart
        Cart.objects.filter(pk=order.cart_id).update(status=Cart.CONVERTED)
    transaction.on_commit(lambda: emails.order_paid(order))
    return order, True


@transaction.atomic
def mark_payment_failed(order, message=""):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.is_paid:
        return order
    order.payment_status = Order.PAY_FAILED
    order.save(update_fields=["payment_status", "updated_at"])
    add_event(order, OrderEvent.PAYMENT, message or "Payment failed.", customer_visible=True)
    from apps.notifications import emails
    transaction.on_commit(lambda: emails.payment_failed(order))
    return order


@transaction.atomic
def expire_order(order, reason="Checkout expired without payment"):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.is_paid or order.payment_status == Order.PAY_PENDING or order.status != Order.PENDING_PAYMENT:
        return False
    if order.reservation_expires_at is None:
        # Orders created by staff (e.g. from a quote) stay payable until staff cancel them.
        return False
    inventory.release_order(order, note=reason)
    if hasattr(order, "redemption"):
        order.redemption.delete()
    order.payment_status = Order.PAY_EXPIRED
    order.status = Order.CANCELLED
    order.cancelled_at = timezone.now()
    order.save(update_fields=["payment_status", "status", "cancelled_at", "updated_at"])
    add_event(order, OrderEvent.STATUS, reason, from_status=Order.PENDING_PAYMENT, to_status=Order.CANCELLED)
    return True


class TransitionError(Exception):
    pass


@transaction.atomic
def set_status(order, new_status, *, actor=None, note="", request=None, notify=True):
    from apps.notifications import emails

    order = Order.objects.select_for_update().get(pk=order.pk)
    if new_status not in Order.STAFF_SETTABLE:
        raise TransitionError("That status is set automatically by payments and refunds.")
    if new_status == order.status:
        return order
    if not order.is_paid and new_status != Order.CANCELLED:
        raise TransitionError("Unpaid orders can only be cancelled.")
    if order.status in (Order.CANCELLED, Order.REFUNDED):
        raise TransitionError("This order is closed.")
    old = order.status
    if new_status == Order.CANCELLED:
        inventory.release_order(order, note="Order cancelled")
        order.cancelled_at = timezone.now()
        if not order.is_paid:
            order.payment_status = Order.PAY_EXPIRED
            if hasattr(order, "redemption"):
                order.redemption.delete()
    order.status = new_status
    order.save()
    add_event(order, OrderEvent.STATUS, note, from_status=old, to_status=new_status, actor=actor,
              customer_visible=True)
    audit.log("order.status", request=request, actor=actor, target=order, summary=f"{order.number}: {old} → {new_status}")
    if notify and new_status in CUSTOMER_EMAIL_STATUSES and order.is_paid:
        tpl = CUSTOMER_EMAIL_STATUSES[new_status]
        transaction.on_commit(lambda: emails.order_status(order, tpl))
    return order
