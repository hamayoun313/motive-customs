"""Cart, checkout and Stripe payment lifecycle (Stripe API mocked; webhooks signed locally)."""
from decimal import Decimal

import pytest

from apps.commerce.models import Order
from apps.inventory.models import StockMovement
from apps.inventory.services import expire_stale_reservations
from apps.payments.models import Payment, Refund, StripeEvent

from .conftest import session_completed_event, signed_webhook

ADDRESS = {"email": "buyer@example.test", "phone": "0400 000 000", "first_name": "Bea", "last_name": "Buyer",
           "shipping_name": "Bea Buyer", "shipping_line1": "1 Test St", "shipping_suburb": "Dandenong",
           "shipping_state": "VIC", "shipping_postcode": "3175", "billing_same": "on", "accept_terms": "on"}


def add_to_cart(client, variant, qty=1, **extra):
    return client.post("/cart/add/", {"variant": variant.pk, "quantity": qty, **extra},
                       headers={"Accept": "application/json"})


def checkout(client, method, **overrides):
    return client.post("/checkout/", {**ADDRESS, "shipping_method_id": method.pk, **overrides})


@pytest.mark.django_db
def test_browser_supplied_prices_are_ignored(client, product, shipping, fake_stripe):
    p, v = product
    add_to_cart(client, v, 1, price="0.01", unit_price="0.01")
    r = checkout(client, shipping.standard, total="0.01", subtotal="0.01")
    assert r.status_code == 302 and r["Location"].startswith("https://checkout.stripe.com/")
    order = Order.objects.get()
    assert order.subtotal == Decimal("200.00")
    assert order.shipping_total == Decimal("15.00")
    assert order.total == Decimal("215.00")
    params, options = fake_stripe.sessions_created[0]
    assert sum(i["quantity"] * i["price_data"]["unit_amount"] for i in params["line_items"]) == 21500
    assert options["idempotency_key"]


@pytest.mark.django_db
def test_order_is_not_paid_until_webhook(client, product, shipping, fake_stripe):
    p, v = product
    add_to_cart(client, v, 2)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    assert order.payment_status == Order.PAY_UNPAID and order.status == Order.PENDING_PAYMENT
    v.refresh_from_db()
    assert (v.stock_on_hand, v.stock_reserved) == (3, 2)
    # Visiting the success page must not mark anything paid.
    client.get(f"/checkout/complete/{order.public_token}/?session_id=cs_test_1")
    order.refresh_from_db()
    assert order.payment_status == Order.PAY_UNPAID


@pytest.mark.django_db
def test_paid_webhook_marks_paid_commits_stock_and_is_idempotent(client, product, shipping, fake_stripe, mailoutbox,
                                                                django_capture_on_commit_callbacks):
    p, v = product
    add_to_cart(client, v, 2)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    payment = Payment.objects.get(order=order)
    event = session_completed_event(order, payment)
    with django_capture_on_commit_callbacks(execute=True):
        assert signed_webhook(client, event).status_code == 200
    order.refresh_from_db()
    v.refresh_from_db()
    assert order.payment_status == Order.PAY_PAID and order.status == Order.PAYMENT_CONFIRMED
    assert (v.stock_on_hand, v.stock_reserved) == (1, 0)
    sent = len(mailoutbox)
    assert any("buyer@example.test" in m.to for m in mailoutbox)
    # Stripe retries the same event: nothing changes, no second email, no double stock deduction.
    with django_capture_on_commit_callbacks(execute=True):
        assert signed_webhook(client, event).status_code == 200
    v.refresh_from_db()
    assert (v.stock_on_hand, v.stock_reserved) == (1, 0)
    assert len(mailoutbox) == sent
    assert StripeEvent.objects.count() == 1
    assert StockMovement.objects.filter(variant=v, reason=StockMovement.SALE).count() == 1


@pytest.mark.django_db
def test_webhook_with_wrong_amount_is_not_marked_paid(client, product, shipping, fake_stripe):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    payment = Payment.objects.get(order=order)
    r = signed_webhook(client, session_completed_event(order, payment, amount=100))
    assert r.status_code == 500
    order.refresh_from_db()
    assert order.payment_status == Order.PAY_UNPAID


@pytest.mark.django_db
def test_unsigned_or_forged_webhooks_are_rejected(client, product, shipping, fake_stripe):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    payment = Payment.objects.get(order=order)
    import json
    payload = json.dumps(session_completed_event(order, payment))
    assert client.post("/webhooks/stripe/", data=payload, content_type="application/json").status_code == 400
    assert client.post("/webhooks/stripe/", data=payload, content_type="application/json",
                       headers={"Stripe-Signature": "t=1,v1=deadbeef"}).status_code == 400
    order.refresh_from_db()
    assert order.payment_status == Order.PAY_UNPAID


@pytest.mark.django_db
def test_live_mode_events_rejected_without_owner_approval(client, product, shipping, fake_stripe):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    event = session_completed_event(order, Payment.objects.get(order=order))
    event["livemode"] = True
    assert signed_webhook(client, event).status_code == 400
    order.refresh_from_db()
    assert not order.is_paid


@pytest.mark.django_db
def test_cannot_oversell(client, product, shipping, fake_stripe):
    p, v = product
    r = add_to_cart(client, v, 5)
    assert r.json()["ok"] is False
    add_to_cart(client, v, 3)
    checkout(client, shipping.pickup)
    v.refresh_from_db()
    assert v.available == 0
    # A second shopper can't buy the reserved units.
    from django.test import Client
    other = Client()
    assert add_to_cart(other, v, 1).json()["ok"] is False


@pytest.mark.django_db
def test_abandoned_checkout_releases_stock(client, product, shipping, fake_stripe):
    from datetime import timedelta

    from django.utils import timezone
    p, v = product
    add_to_cart(client, v, 2)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    Order.objects.filter(pk=order.pk).update(reservation_expires_at=timezone.now() - timedelta(minutes=1))
    assert expire_stale_reservations() == 1
    v.refresh_from_db()
    order.refresh_from_db()
    assert v.stock_reserved == 0 and v.stock_on_hand == 3
    assert order.payment_status == Order.PAY_EXPIRED


@pytest.mark.django_db
def test_resubmitting_checkout_reuses_order(client, product, shipping, fake_stripe):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    checkout(client, shipping.pickup)
    assert Order.objects.count() == 1
    assert Payment.objects.count() == 1


@pytest.mark.django_db
def test_checkout_without_stripe_keys_fails_safely(client, product, shipping, settings):
    settings.STRIPE_SECRET_KEY = ""
    p, v = product
    add_to_cart(client, v)
    r = checkout(client, shipping.pickup)
    assert r.status_code == 200
    assert "Online payment isn&#x27;t available yet" in r.content.decode()
    assert not Order.objects.filter(payment_status=Order.PAY_PAID).exists()


@pytest.mark.django_db
def test_live_keys_blocked_without_approval(settings):
    from apps.payments import stripe_service
    settings.STRIPE_SECRET_KEY = "sk_live_example"
    settings.STRIPE_ALLOW_LIVE_MODE = False
    with pytest.raises(stripe_service.PaymentConfigError):
        stripe_service.client()


@pytest.mark.django_db
def test_quote_only_products_cannot_be_added(client, product):
    from apps.catalog.models import Product
    p, v = product
    Product.objects.filter(pk=p.pk).update(purchase_type=Product.QUOTE_ONLY)
    assert add_to_cart(client, v).json()["ok"] is False


@pytest.mark.django_db
def test_refund_with_restock(client, product, shipping, fake_stripe, make_user):
    from apps.core import permissions as rbac
    p, v = product
    add_to_cart(client, v, 2)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    item = order.items.get()
    staff = make_user(rbac.OWNER)
    client.force_login(staff)
    r = client.post(f"/dashboard/orders/{order.pk}/refund/", {"amount": "100.00", "reason": "Damaged in transit",
                                                               "confirm": "yes", f"restock_{item.pk}": "1"})
    assert r.status_code == 302
    order.refresh_from_db()
    v.refresh_from_db()
    assert order.refunded_total == Decimal("100.00") and order.payment_status == Order.PAY_PARTIAL
    assert v.stock_on_hand == 2
    assert Refund.objects.get().status == Refund.SUCCEEDED
    params, options = fake_stripe.refunds_created[0]
    assert params["amount"] == 10000 and options["idempotency_key"]
    # Can't refund more than what's left.
    r = client.post(f"/dashboard/orders/{order.pk}/refund/", {"amount": "500.00", "reason": "x", "confirm": "yes"},
                    follow=True)
    assert "Maximum refundable" in r.content.decode()


@pytest.mark.django_db
def test_invoice_only_says_tax_invoice_when_gst_confirmed(client, product, shipping, fake_stripe, make_user):
    from apps.core import permissions as rbac
    from apps.core.models import BusinessSettings
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    client.force_login(make_user(rbac.OWNER))
    url = f"/dashboard/orders/{order.pk}/invoice/"
    assert "TAX INVOICE" not in client.get(url).content.decode()
    BusinessSettings.load()
    BusinessSettings.objects.update(gst_registered=True, abn="12 345 678 901")
    assert "TAX INVOICE" not in client.get(url).content.decode()
    BusinessSettings.objects.update(tax_settings_confirmed=True)
    from django.core.cache import cache
    cache.clear()
    assert "TAX INVOICE" in client.get(url).content.decode()


@pytest.mark.django_db
def test_refund_requires_permission(client, product, shipping, fake_stripe, make_user):
    from apps.core import permissions as rbac
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    client.force_login(make_user(rbac.FULFILMENT))
    r = client.post(f"/dashboard/orders/{order.pk}/refund/", {"amount": "10", "reason": "x", "confirm": "yes"})
    assert r.status_code == 403
    assert not fake_stripe.refunds_created
