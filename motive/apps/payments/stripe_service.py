"""Stripe integration (official `stripe` SDK, Checkout Sessions).

Card details are entered only on Stripe-hosted Checkout, so they never touch our
servers. Which payment methods appear (cards, Apple Pay, Google Pay, Afterpay,
etc.) is controlled in the Stripe Dashboard and depends on account eligibility.
"""
import logging
import uuid
from datetime import timedelta
from decimal import Decimal

import stripe
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from apps.commerce import orders as order_service
from apps.commerce.models import Order, OrderEvent

from .models import Payment, Refund, StripeEvent

logger = logging.getLogger(__name__)


class PaymentConfigError(Exception):
    pass


class RefundError(Exception):
    pass


def client():
    key = settings.STRIPE_SECRET_KEY
    if not key:
        raise PaymentConfigError("Stripe is not configured. Add STRIPE_SECRET_KEY (test mode) to the environment.")
    if key.startswith(("sk_live_", "rk_live_")) and not settings.STRIPE_ALLOW_LIVE_MODE:
        raise PaymentConfigError("Live Stripe keys are blocked until the owner enables STRIPE_ALLOW_LIVE_MODE.")
    return stripe.StripeClient(key)


def is_configured():
    try:
        client()
        return True
    except PaymentConfigError:
        return False


def cents(amount):
    return int((Decimal(amount) * 100).quantize(Decimal("1")))


def _line_items(order):
    items = []
    for it in order.items.all():
        name = it.product_name + (f" — {it.variant_name}" if it.variant_name else "")
        items.append({"quantity": it.quantity, "price_data": {
            "currency": "aud", "unit_amount": cents(it.unit_price), "product_data": {"name": name[:250]}}})
    if order.shipping_total > 0:
        items.append({"quantity": 1, "price_data": {"currency": "aud", "unit_amount": cents(order.shipping_total),
                                                    "product_data": {"name": order.shipping_method_name or "Delivery"}}})
    if order.gst_registered and not order.prices_include_gst and order.tax_total > 0:
        items.append({"quantity": 1, "price_data": {"currency": "aud", "unit_amount": cents(order.tax_total),
                                                    "product_data": {"name": "GST"}}})
    total = sum(i["quantity"] * i["price_data"]["unit_amount"] for i in items)
    if order.discount_total > 0 or total != cents(order.total):
        count = sum(it.quantity for it in order.items.all())
        label = f"Motive Customs order {order.number} ({count} item{'s' if count != 1 else ''})"
        if order.discount_code:
            label += f", code {order.discount_code} applied"
        items = [{"quantity": 1, "price_data": {"currency": "aud", "unit_amount": cents(order.total),
                                                "product_data": {"name": label}}}]
    return items


def create_checkout_session(order):
    """Return a Payment with a Stripe Checkout URL. Reuses an open session when possible."""
    if order.is_paid:
        raise PaymentConfigError("Order already paid.")
    sc = client()
    open_payment = order.payments.filter(status=Payment.CREATED, stripe_checkout_session_id__isnull=False,
                                         amount=order.total).first()
    if open_payment and open_payment.created_at > timezone.now() - timedelta(minutes=25):
        return open_payment

    attempt = order.payments.count() + 1
    payment = Payment.objects.create(order=order, amount=order.total, currency="AUD",
                                     idempotency_key=f"order-{order.pk}-{order.total}-attempt-{attempt}")
    base = settings.SITE_URL
    params = {
        "mode": "payment",
        "currency": "aud",
        "line_items": _line_items(order),
        "customer_email": order.email,
        "client_reference_id": order.number,
        "metadata": {"order_id": str(order.pk), "order_number": order.number, "payment_id": str(payment.pk)},
        "payment_intent_data": {
            "description": f"Motive Customs order {order.number}",
            "metadata": {"order_id": str(order.pk), "order_number": order.number},
        },
        "success_url": f"{base}/checkout/complete/{order.public_token}/?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base}/checkout/cancelled/{order.public_token}/",
        "expires_at": int((timezone.now() + timedelta(minutes=31)).timestamp()),
    }
    session = sc.v1.checkout.sessions.create(params=params, options={"idempotency_key": payment.idempotency_key})
    payment.stripe_checkout_session_id = session.id
    payment.checkout_url = session.url
    payment.livemode = bool(session.livemode)
    payment.save()
    order_service.add_event(order, OrderEvent.PAYMENT, "Stripe Checkout session created.")
    return payment


# ------------------------------------------------------------------ webhooks
def verify_event(payload, sig_header):
    secret = settings.STRIPE_WEBHOOK_SECRET
    if not secret:
        raise PaymentConfigError("STRIPE_WEBHOOK_SECRET is not configured.")
    return stripe.Webhook.construct_event(payload, sig_header, secret)


def record_event(event):
    """Store an event once. Returns (StripeEvent, created)."""
    try:
        with transaction.atomic():
            return StripeEvent.objects.create(event_id=event["id"], type=event["type"],
                                              livemode=bool(event.get("livemode")), payload=event), True
    except IntegrityError:
        return StripeEvent.objects.get(event_id=event["id"]), False


def _order_for_session(session):
    meta = session.get("metadata") or {}
    order = None
    if meta.get("order_id"):
        order = Order.objects.filter(pk=meta["order_id"]).first()
    payment = Payment.objects.filter(stripe_checkout_session_id=session["id"]).first()
    if order is None and payment:
        order = payment.order
    return order, payment


def _session_paid(session):
    order, payment = _order_for_session(session)
    if order is None:
        raise ValueError(f"No order for session {session['id']}")
    if session.get("currency") != "aud" or session.get("amount_total") != cents(order.total):
        order_service.add_event(order, OrderEvent.SYSTEM,
                                f"Payment amount mismatch: Stripe {session.get('amount_total')} {session.get('currency')}"
                                f" vs order {cents(order.total)} aud. Not marked paid — investigate.")
        raise ValueError("Amount mismatch")
    if payment:
        payment.status = Payment.SUCCEEDED
        payment.stripe_payment_intent_id = session.get("payment_intent") or ""
        payment.livemode = bool(session.get("livemode"))
        payment.save()
    order_service.mark_paid(order, payment=payment)


def handle_event(event):
    stored, created = record_event(event)
    if not created and stored.status == "processed":
        return "duplicate"
    obj = event["data"]["object"]
    etype = event["type"]
    try:
        if etype == "checkout.session.completed":
            if obj.get("payment_status") in ("paid", "no_payment_required"):
                _session_paid(obj)
            else:
                order, payment = _order_for_session(obj)
                if order and not order.is_paid:
                    Order.objects.filter(pk=order.pk).update(payment_status=Order.PAY_PENDING)
                    if payment:
                        Payment.objects.filter(pk=payment.pk).update(status=Payment.PENDING,
                                                                     stripe_payment_intent_id=obj.get("payment_intent") or "")
                    order_service.add_event(order, OrderEvent.PAYMENT, "Payment submitted; awaiting confirmation.",
                                            customer_visible=True)
        elif etype == "checkout.session.async_payment_succeeded":
            _session_paid(obj)
        elif etype == "checkout.session.async_payment_failed":
            order, payment = _order_for_session(obj)
            if payment:
                Payment.objects.filter(pk=payment.pk).update(status=Payment.FAILED)
            if order:
                order_service.mark_payment_failed(order, "Payment failed after checkout.")
                Order.objects.filter(pk=order.pk).update(payment_status=Order.PAY_FAILED)
                order_service.expire_order(Order.objects.get(pk=order.pk), reason="Payment failed")
        elif etype == "checkout.session.expired":
            order, payment = _order_for_session(obj)
            if payment and payment.status == Payment.CREATED:
                Payment.objects.filter(pk=payment.pk).update(status=Payment.EXPIRED)
            if order and not order.is_paid and not order.payments.filter(status=Payment.CREATED).exclude(
                    stripe_checkout_session_id=obj["id"]).exists():
                order_service.expire_order(order)
        elif etype == "payment_intent.payment_failed":
            meta = obj.get("metadata") or {}
            order = Order.objects.filter(pk=meta.get("order_id")).first() if meta.get("order_id") else None
            if order and not order.is_paid:
                err = (obj.get("last_payment_error") or {}).get("message", "Payment was declined.")
                order_service.add_event(order, OrderEvent.PAYMENT, f"Payment attempt failed: {err}")
        elif etype in ("refund.created", "refund.updated", "charge.refund.updated"):
            sync_refund(obj)
        elif etype == "charge.refunded":
            for r in (obj.get("refunds") or {}).get("data", []):
                sync_refund(r)
        stored.status = "processed"
        stored.error = ""
    except Exception as e:  # recorded for staff; Stripe will retry on non-2xx
        logger.exception("Stripe webhook processing failed for %s", event.get("id"))
        stored.status = "error"
        stored.error = str(e)[:2000]
        stored.processed_at = timezone.now()
        stored.save(update_fields=["status", "error", "processed_at"])
        raise
    stored.processed_at = timezone.now()
    stored.save(update_fields=["status", "error", "processed_at"])
    return "processed"


# ------------------------------------------------------------------ refunds
def create_refund(order, amount, reason, *, restock=None, actor=None, request=None):
    """Issue a (partial) refund through Stripe. `restock` is {order_item_id: qty}."""
    from apps.core import audit

    amount = Decimal(amount).quantize(Decimal("0.01"))
    if amount <= 0:
        raise RefundError("Refund amount must be greater than zero.")
    sc = client()
    with transaction.atomic():
        locked = Order.objects.select_for_update().get(pk=order.pk)
        if not locked.is_paid:
            raise RefundError("Only paid orders can be refunded.")
        in_flight = locked.refunds.filter(status__in=[Refund.PENDING, Refund.SUCCEEDED]).aggregate(
            s=Sum("amount"))["s"] or Decimal("0")
        if amount > locked.total - in_flight:
            raise RefundError(f"Maximum refundable is ${locked.total - in_flight:.2f}.")
        payment = locked.payments.filter(status=Payment.SUCCEEDED).exclude(stripe_payment_intent_id="").first()
        if payment is None:
            raise RefundError("No successful Stripe payment found for this order.")
        refund = Refund.objects.create(payment=payment, order=locked, amount=amount, reason=reason[:240],
                                       restock=bool(restock), created_by=actor,
                                       restock_items={str(k): int(v) for k, v in (restock or {}).items() if int(v) > 0},
                                       idempotency_key=f"refund-{locked.pk}-{uuid.uuid4().hex}")
    try:
        r = sc.v1.refunds.create(params={
            "payment_intent": payment.stripe_payment_intent_id, "amount": cents(amount),
            "metadata": {"order_id": str(order.pk), "refund_id": str(refund.pk)},
        }, options={"idempotency_key": refund.idempotency_key})
    except stripe.StripeError as e:
        refund.status = Refund.FAILED
        refund.failure_message = (getattr(e, "user_message", None) or str(e))[:300]
        refund.save()
        raise RefundError(f"Stripe declined the refund: {refund.failure_message}")
    refund.stripe_refund_id = r.id
    refund.save(update_fields=["stripe_refund_id", "updated_at"])
    audit.log("payment.refund", request=request, actor=actor, target=order,
              summary=f"Refund ${amount} on {order.number}: {reason}", data={"stripe_refund_id": r.id})
    if r.status == "succeeded":
        apply_refund_success(refund, actor=actor)
    elif r.status in ("failed", "canceled"):
        refund.status = Refund.FAILED
        refund.save(update_fields=["status", "updated_at"])
    refund.refresh_from_db()
    return refund


@transaction.atomic
def apply_refund_success(refund, actor=None):
    from apps.inventory import services as inventory
    from apps.notifications import emails

    refund = Refund.objects.select_for_update().get(pk=refund.pk)
    if refund.status == Refund.SUCCEEDED:
        return refund
    order = Order.objects.select_for_update().get(pk=refund.order_id)
    refund.status = Refund.SUCCEEDED
    refund.save(update_fields=["status", "updated_at"])
    order.refunded_total = min(order.refunded_total + refund.amount, order.total)
    full = order.refunded_total >= order.total
    order.payment_status = Order.PAY_REFUNDED if full else Order.PAY_PARTIAL
    old = order.status
    order.status = Order.REFUNDED if full else Order.PARTIALLY_REFUNDED
    order.save(update_fields=["refunded_total", "payment_status", "status", "updated_at"])
    if refund.restock_items:
        inventory.restock_items(order, {int(k): v for k, v in refund.restock_items.items()},
                                actor=actor or refund.created_by, note=f"Refund {refund.pk}")
    order_service.add_event(order, OrderEvent.PAYMENT, f"Refund of ${refund.amount} processed. {refund.reason}",
                            actor=actor, customer_visible=True)
    order_service.add_event(order, OrderEvent.STATUS, from_status=old, to_status=order.status, actor=actor,
                            customer_visible=True)
    transaction.on_commit(lambda: emails.refund_confirmed(order, refund))
    return refund


def sync_refund(obj):
    """Reconcile a Stripe refund object (from webhook) with our records."""
    refund = Refund.objects.filter(stripe_refund_id=obj.get("id")).first()
    if refund is None:
        meta = obj.get("metadata") or {}
        if meta.get("refund_id"):
            refund = Refund.objects.filter(pk=meta["refund_id"]).first()
    if refund is None:
        # Refund made directly in the Stripe Dashboard: record it against the order.
        pi = obj.get("payment_intent")
        payment = Payment.objects.filter(stripe_payment_intent_id=pi).first() if pi else None
        if payment is None:
            return
        refund = Refund.objects.create(payment=payment, order=payment.order, amount=Decimal(obj["amount"]) / 100,
                                       reason="Refunded in Stripe Dashboard", stripe_refund_id=obj["id"],
                                       idempotency_key=f"stripe-{obj['id']}")
    status = obj.get("status")
    if status == "succeeded":
        apply_refund_success(refund)
    elif status in ("failed", "canceled") and refund.status != Refund.SUCCEEDED:
        refund.status = Refund.FAILED
        refund.failure_message = (obj.get("failure_reason") or status)[:300]
        refund.save(update_fields=["status", "failure_message", "updated_at"])
