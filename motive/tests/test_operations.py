"""Back-office and customer-account workflows beyond checkout."""
from decimal import Decimal

import pytest

from apps.commerce.models import Discount, Order
from apps.core import permissions as rbac
from apps.inventory.models import StockMovement
from apps.payments.models import Payment

from .conftest import session_completed_event, signed_webhook
from .test_checkout import add_to_cart, checkout


@pytest.mark.django_db
def test_percent_discount_applied_server_side(client, product, shipping, fake_stripe):
    Discount.objects.create(code="TEST10", name="Test", kind=Discount.PERCENT, value=Decimal("10"),
                            is_active=True)
    p, v = product
    add_to_cart(client, v)
    r = client.post("/cart/discount/", {"code": "test10"}, headers={"Accept": "application/json"})
    assert r.json()["ok"] is True and r.json()["discount"] == "20.00"
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    assert order.discount_total == Decimal("20.00") and order.total == Decimal("180.00")


@pytest.mark.django_db
def test_unknown_discount_rejected(client, product):
    p, v = product
    add_to_cart(client, v)
    r = client.post("/cart/discount/", {"code": "NOPE"}, headers={"Accept": "application/json"})
    assert r.json()["ok"] is False


@pytest.mark.django_db
def test_gst_component_when_registered(product, shipping):
    from apps.commerce import pricing
    from apps.commerce.cart import add_item
    from apps.commerce.models import Cart
    from apps.core.models import BusinessSettings
    b = BusinessSettings.load()
    b.gst_registered, b.prices_include_gst = True, True
    b.save()
    from django.core.cache import cache
    cache.clear()
    p, v = product
    cart = Cart.objects.create()
    add_item(cart, v.pk, 1)
    lines, _ = pricing.build_lines(cart)
    t = pricing.calculate(lines, shipping_method_id=shipping.pickup.pk)
    assert t.total == Decimal("200.00")
    assert t.tax_total == Decimal("18.18")


@pytest.mark.django_db
def test_newsletter_requires_consent(client):
    from apps.content.models import NewsletterSubscriber
    client.post("/newsletter/", {"email": "n@example.test"})
    assert not NewsletterSubscriber.objects.exists()
    client.post("/newsletter/", {"email": "n@example.test", "consent": "on"})
    assert NewsletterSubscriber.objects.filter(email="n@example.test", is_active=True).exists()


@pytest.mark.django_db
def test_inventory_adjustment_logged_and_cannot_go_negative(client, product, make_user):
    from apps.core.models import AuditLog
    p, v = product
    client.force_login(make_user(rbac.INVENTORY_MANAGER))
    client.post(f"/dashboard/inventory/{v.pk}/adjust/", {"mode": "delta", "qty": "5", "reason": "received",
                                                         "note": "Delivery"})
    v.refresh_from_db()
    assert v.stock_on_hand == 8
    client.post(f"/dashboard/inventory/{v.pk}/adjust/", {"mode": "delta", "qty": "-50"})
    v.refresh_from_db()
    assert v.stock_on_hand == 8
    # "sale" can't be forged through the adjustment form.
    client.post(f"/dashboard/inventory/{v.pk}/adjust/", {"mode": "set", "qty": "6", "reason": "sale"})
    v.refresh_from_db()
    assert v.stock_on_hand == 6
    assert not StockMovement.objects.filter(variant=v, reason=StockMovement.SALE).exists()
    assert AuditLog.objects.filter(action__startswith="inventory").count() >= 2


@pytest.mark.django_db
def test_fulfilment_status_update_emails_customer(client, product, shipping, fake_stripe, make_user, mailoutbox,
                                                   django_capture_on_commit_callbacks):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    client.force_login(make_user(rbac.FULFILMENT))
    with django_capture_on_commit_callbacks(execute=True):
        r = client.post(f"/dashboard/orders/{order.pk}/status/", {"status": Order.READY_FOR_PICKUP,
                                                                   "notify": "1"})
    assert r.status_code == 302
    order.refresh_from_db()
    assert order.status == Order.READY_FOR_PICKUP
    assert any("buyer@example.test" in m.to for m in mailoutbox)
    assert order.events.exists()


@pytest.mark.django_db
def test_staff_cannot_mark_order_paid_manually(client, product, shipping, fake_stripe, make_user):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    client.force_login(make_user(rbac.OWNER))
    client.post(f"/dashboard/orders/{order.pk}/status/", {"status": Order.PAYMENT_CONFIRMED})
    client.post(f"/dashboard/orders/{order.pk}/status/", {"status": Order.SHIPPED})
    order.refresh_from_db()
    assert order.payment_status == Order.PAY_UNPAID
    assert order.status == Order.PENDING_PAYMENT


@pytest.mark.django_db
def test_email_verification_link(client, mailoutbox):
    import re
    from apps.accounts.models import User
    client.post("/account/register/", {"email": "v@example.test", "first_name": "V", "last_name": "E",
                                       "password1": "Test-only-pass-91!", "password2": "Test-only-pass-91!"})
    path = re.search(r"/account/verify/[0-9a-f-]+/", mailoutbox[0].body).group(0)
    client.get(path)
    assert User.objects.get(email="v@example.test").email_verified
    # Single use.
    User.objects.filter(email="v@example.test").update(email_verified=False)
    client.get(path)
    assert not User.objects.get(email="v@example.test").email_verified


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/account/", "/account/orders/", "/account/addresses/", "/account/addresses/new/",
                                  "/account/vehicles/", "/account/vehicles/new/", "/account/wishlist/",
                                  "/account/enquiries/", "/account/profile/", "/account/security/"])
def test_customer_account_pages(client, make_user, seeded, path):
    client.force_login(make_user(rbac.CUSTOMER))
    assert client.get(path).status_code == 200


@pytest.mark.django_db
def test_customer_can_save_address_and_vehicle(client, make_user, seeded):
    from apps.vehicles.models import Make
    u = make_user(rbac.CUSTOMER)
    client.force_login(u)
    r = client.post("/account/addresses/new/", {"full_name": "C U", "line1": "1 Road", "suburb": "Dandenong",
                                                "state": "VIC", "postcode": "3175", "phone": "0400000000",
                                                "is_default": "on"})
    assert r.status_code == 302 and u.addresses.count() == 1
    make = Make.objects.get(slug="ford")
    model = make.models.first()
    r = client.post("/account/vehicles/new/", {"make": make.pk, "model": model.pk, "year": "2022",
                                               "nickname": "Ute"})
    assert r.status_code == 302 and u.vehicles.count() == 1


@pytest.mark.django_db
def test_customer_csv_export_is_formula_safe(client, make_user):
    from apps.accounts.models import User
    User.objects.create_user(email="evil@example.test", password="x" * 12, first_name="=HYPERLINK(\"x\")")
    client.force_login(make_user(rbac.OWNER))
    r = client.get("/dashboard/customers/?export=csv")
    body = b"".join(r.streaming_content).decode() if r.streaming else r.content.decode()
    assert "'=HYPERLINK" in body and ",=HYPERLINK" not in body
