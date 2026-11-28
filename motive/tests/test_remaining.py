"""Recovery codes, reviews, cart reminders, quotes and shipments."""
from datetime import timedelta
from decimal import Decimal

import pyotp
import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import ProductReview
from apps.commerce.models import Cart, Order, Shipment
from apps.core import permissions as rbac
from apps.payments.models import Payment
from apps.services.models import Enquiry, Quote, QuoteItem
from apps.services.quotes import send_quote

from .conftest import PASSWORD, session_completed_event, signed_webhook
from .test_checkout import add_to_cart, checkout


@pytest.mark.django_db
def test_recovery_code_signs_in_once(client, make_user):
    from apps.accounts import recovery
    user = make_user(rbac.OWNER, email="rec@example.test")
    code = recovery.generate(user)[0]
    client.post("/account/login/", {"email": user.email, "password": PASSWORD})
    assert client.post("/account/login/verify/", {"code": code}).status_code == 302
    assert client.get("/dashboard/").status_code == 200
    client.post("/account/logout/")
    client.post("/account/login/", {"email": user.email, "password": PASSWORD})
    client.post("/account/login/verify/", {"code": code})
    assert client.get("/dashboard/").status_code == 302
    client.post("/account/login/", {"email": user.email, "password": PASSWORD})
    totp = pyotp.TOTP(user.mfa_secret).now()
    assert client.post("/account/login/verify/", {"code": totp}).status_code == 302
    assert client.get("/dashboard/").status_code == 200


@pytest.mark.django_db
def test_enabling_mfa_shows_recovery_codes_once(client, make_user):
    user = make_user(rbac.CUSTOMER, email="m@example.test", mfa=False)
    client.force_login(user)
    page = client.get("/account/security/")
    secret = page.context["secret"]
    client.post("/account/security/", {"action": "enable", "code": pyotp.TOTP(secret).now()})
    shown = client.get("/account/security/")
    assert shown.context["recovery_codes"]
    again = client.get("/account/security/")
    assert again.context["recovery_codes"] is None
    user.refresh_from_db()
    assert user.mfa_enabled and user.recovery_codes.filter(used_at__isnull=True).count() == 8


@pytest.mark.django_db
def test_staff_mfa_reset_deletes_recovery_codes(client, make_user):
    from apps.accounts import recovery
    owner = make_user(rbac.OWNER)
    other = make_user(rbac.SUPPORT, email="s@example.test")
    recovery.generate(other)
    client.force_login(owner)
    client.post(f"/dashboard/staff/{other.pk}/", {"email": other.email, "first_name": "S", "last_name": "U",
                                                  "phone": "", "role": rbac.SUPPORT, "is_active": "on",
                                                  "reset_mfa": "1"})
    other.refresh_from_db()
    assert not other.mfa_enabled and not other.recovery_codes.exists()


@pytest.mark.django_db
def test_review_stays_hidden_until_staff_publish(client, product, make_user):
    p, v = product
    buyer = make_user(rbac.CUSTOMER, email="buyer2@example.test")
    order = Order.objects.create(checkout_key="rev1", user=buyer, email=buyer.email, first_name="B", last_name="B",
                                 payment_status=Order.PAY_PAID, status=Order.PAYMENT_CONFIRMED, total=10)
    order.items.create(product=p, product_name=p.name, sku="TG-1", purchase_type="standard", tax_class="taxable",
                       unit_price=10, quantity=1, line_subtotal=10, line_total=10)
    client.force_login(buyer)
    client.post(f"/products/{p.slug}/review/", {"rating": "5", "title": "<script>alert(1)</script>",
                                                "body": "Fitted well and the finish is solid."})
    review = ProductReview.objects.get()
    assert review.status == ProductReview.PENDING and review.verified_purchase
    public = client.get(p.get_absolute_url()).content.decode()
    assert "<script>alert" not in public and "Fitted well" not in public
    stranger = make_user(rbac.CUSTOMER, email="nope@example.test")
    client.force_login(stranger)
    client.post(f"/products/{p.slug}/review/", {"rating": "1", "title": "Bad", "body": "I never bought this item."})
    assert ProductReview.objects.count() == 1
    staff = make_user(rbac.CONTENT_EDITOR)
    client.force_login(staff)
    assert client.post("/dashboard/reviews/", {"id": review.pk, "decision": "published"}).status_code == 403
    client.force_login(make_user(rbac.INVENTORY_MANAGER))
    client.post("/dashboard/reviews/", {"id": review.pk, "decision": "published"})
    page = client.get(p.get_absolute_url()).content.decode()
    assert "Fitted well" in page and "<script>" not in page and "&lt;script&gt;" in page


@pytest.mark.django_db
def test_cart_reminder_only_for_opted_in_customers(product, make_user, mailoutbox):
    p, v = product
    opted = make_user(rbac.CUSTOMER, email="yes@example.test")
    opted.marketing_consent = True
    opted.save()
    quiet = make_user(rbac.CUSTOMER, email="no@example.test")
    for user in (opted, quiet):
        cart = Cart.objects.create(user=user)
        cart.items.create(variant=v, quantity=1)
        Cart.objects.filter(pk=cart.pk).update(updated_at=timezone.now() - timedelta(hours=5))
    call_command("send_cart_reminders")
    assert [m.to for m in mailoutbox] == [["yes@example.test"]]
    call_command("send_cart_reminders")
    assert len(mailoutbox) == 1


@pytest.mark.django_db
def test_quote_accept_convert_and_pay(client, fake_stripe, make_user, mailoutbox, django_capture_on_commit_callbacks):
    quote = Quote.objects.create(customer_name="Bea Buyer", customer_email="buyer@example.test",
                                 customer_phone="0400000000")
    QuoteItem.objects.create(quote=quote, description="Caliper painting", quantity=1, unit_price=Decimal("250.00"))
    with django_capture_on_commit_callbacks(execute=True):
        send_quote(quote)
    assert any("buyer@example.test" in m.to for m in mailoutbox)
    quote.refresh_from_db()
    client.post(quote.get_absolute_url(), {"action": "accept"})
    quote.refresh_from_db()
    assert quote.status == Quote.ACCEPTED
    client.force_login(make_user(rbac.SALES_MANAGER))
    response = client.post(f"/dashboard/quotes/{quote.pk}/", {"action": "convert"})
    quote.refresh_from_db()
    order = quote.converted_order
    assert order is not None and order.payment_status == Order.PAY_UNPAID and order.total == Decimal("250.00")
    assert response.status_code == 302
    client.logout()
    pay = client.post(f"/orders/{order.public_token}/pay/")
    assert pay.status_code == 302 and pay["Location"].startswith("https://checkout.stripe.com/")
    signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    order.refresh_from_db()
    assert order.is_paid


@pytest.mark.django_db
def test_shipment_marks_paid_order_shipped(client, product, shipping, fake_stripe, make_user, mailoutbox,
                                           django_capture_on_commit_callbacks):
    p, v = product
    add_to_cart(client, v)
    checkout(client, shipping.standard)
    order = Order.objects.get()
    signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    client.force_login(make_user(rbac.FULFILMENT))
    with django_capture_on_commit_callbacks(execute=True):
        client.post(f"/dashboard/orders/{order.pk}/shipment/", {
            "ship-carrier": "Manual courier", "ship-tracking_number": "TRK123",
            "ship-tracking_url": "https://example.test/track/TRK123", "ship-note": "", "ship-mark_shipped": "on"})
    order.refresh_from_db()
    assert order.status == Order.SHIPPED
    shipment = Shipment.objects.get(order=order)
    assert shipment.tracking_number == "TRK123"
    page = client.get(order.get_absolute_url()).content.decode()
    assert "TRK123" in page
    assert any("buyer@example.test" in m.to for m in mailoutbox)


@pytest.mark.django_db
def test_scheduling_enquiry_sends_appointment_email(client, make_user, mailoutbox, seeded):
    enquiry = Enquiry.objects.create(name="Pat", email="pat@example.test")
    client.force_login(make_user(rbac.SALES_MANAGER))
    client.post(f"/dashboard/enquiries/{enquiry.pk}/", {
        "status": Enquiry.SCHEDULED, "scheduled_for": "2026-12-01 10:00:00", "internal_notes": "", "notify": "1"})
    enquiry.refresh_from_db()
    assert enquiry.status == Enquiry.SCHEDULED
    assert any("pat@example.test" in m.to for m in mailoutbox)


@pytest.mark.django_db
def test_bulk_publish_skips_unpriced_products(client, product, make_user):
    from apps.catalog.models import Product
    p, v = product
    Product.objects.filter(pk=p.pk).update(status=Product.DRAFT)
    bare = Product.objects.create(name="No price", sku="NP", status=Product.DRAFT, price=None,
                                  purchase_type=Product.STANDARD)
    client.force_login(make_user(rbac.INVENTORY_MANAGER))
    client.post("/dashboard/products/bulk/", {"action": "publish", "ids": [p.pk, bare.pk]})
    p.refresh_from_db()
    bare.refresh_from_db()
    assert p.status == Product.PUBLISHED and bare.status == Product.DRAFT


@pytest.mark.django_db
def test_csv_import_creates_a_draft(client, make_user):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.catalog.models import Product
    client.force_login(make_user(rbac.INVENTORY_MANAGER))
    body = "sku,name,status,purchase_type,price\nIMP-1,Imported Part,draft,standard,120.00\n"
    client.post("/dashboard/products/import/", {"file": SimpleUploadedFile("p.csv", body.encode(), content_type="text/csv")})
    client.post("/dashboard/products/import/", {"confirm": "1"})
    imported = Product.objects.get(sku="IMP-1")
    assert imported.name == "Imported Part" and imported.price == Decimal("120.00")
    assert imported.status == Product.DRAFT


@pytest.mark.django_db
def test_failed_cart_reminder_is_retried(product, make_user, monkeypatch):
    from apps.notifications.models import EmailLog

    def fail(cart, lines):
        return EmailLog.objects.create(template="cart_reminder", to=cart.user.email, subject="x",
                                       status=EmailLog.FAILED, error="smtp down")

    monkeypatch.setattr("apps.core.management.commands.send_cart_reminders.emails.cart_reminder", fail)
    p, v = product
    user = make_user(rbac.CUSTOMER, email="retry@example.test")
    user.marketing_consent = True
    user.save()
    cart = Cart.objects.create(user=user)
    cart.items.create(variant=v, quantity=1)
    Cart.objects.filter(pk=cart.pk).update(updated_at=timezone.now() - timedelta(hours=5))
    call_command("send_cart_reminders")
    cart.refresh_from_db()
    assert cart.recovery_sent_at is None


@pytest.mark.django_db
def test_guest_cart_merges_on_login(client, product, make_user):
    p, v = product
    user = make_user(rbac.CUSTOMER, email="merge@example.test", mfa=False)
    add_to_cart(client, v, 2)
    client.post("/account/login/", {"email": user.email, "password": PASSWORD})
    cart = Cart.objects.get(user=user, status=Cart.OPEN)
    assert cart.items.get().quantity == 2


@pytest.mark.django_db
def test_wishlist_toggle(client, product, make_user):
    p, v = product
    client.force_login(make_user(rbac.CUSTOMER, email="wish@example.test"))
    client.post("/account/wishlist/toggle/", {"product": p.pk, "next": p.get_absolute_url()})
    assert client.get("/account/wishlist/").content.decode().count(p.name) >= 1
    client.post("/account/wishlist/toggle/", {"product": p.pk})
    assert p.name not in client.get("/account/wishlist/").content.decode()


@pytest.mark.django_db
def test_low_stock_email_after_payment(client, product, shipping, fake_stripe, mailoutbox,
                                       django_capture_on_commit_callbacks):
    from apps.core.models import BusinessSettings
    b = BusinessSettings.load()
    b.orders_notification_email = "shop@example.test"
    b.low_stock_alerts = True
    b.save()
    p, v = product
    add_to_cart(client, v, 2)
    checkout(client, shipping.pickup)
    order = Order.objects.get()
    with django_capture_on_commit_callbacks(execute=True):
        signed_webhook(client, session_completed_event(order, Payment.objects.get(order=order)))
    assert any("shop@example.test" in m.to and "Low stock" in m.subject for m in mailoutbox)


@pytest.mark.django_db
def test_customer_can_decline_a_quote(client, mailoutbox, django_capture_on_commit_callbacks):
    quote = Quote.objects.create(customer_name="Bea", customer_email="buyer@example.test")
    QuoteItem.objects.create(quote=quote, description="Labour", quantity=1, unit_price=Decimal("80"))
    with django_capture_on_commit_callbacks(execute=True):
        send_quote(quote)
    client.post(quote.get_absolute_url(), {"action": "decline"})
    quote.refresh_from_db()
    assert quote.status == Quote.DECLINED


@pytest.mark.django_db
def test_duplicate_and_archive_product(client, product, make_user):
    from apps.catalog.models import Product
    p, v = product
    client.force_login(make_user(rbac.INVENTORY_MANAGER))
    response = client.post(f"/dashboard/products/{p.pk}/duplicate/")
    assert response.status_code == 302
    copy = Product.objects.exclude(pk=p.pk).get()
    assert copy.status == Product.DRAFT and copy.variants.get().stock_on_hand == 0
    client.post(f"/dashboard/products/{p.pk}/archive/")
    p.refresh_from_db()
    assert p.status == Product.ARCHIVED
    assert client.get(p.get_absolute_url()).status_code == 404
