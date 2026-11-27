import hashlib
import hmac
import json
import time
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.conf import settings
from django.core.management import call_command

from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductVariant
from apps.commerce.models import ShippingMethod, ShippingZone
from apps.core import permissions as rbac

PASSWORD = "Test-only-pass-91!"


@pytest.fixture(autouse=True)
def _clear_cache():
    from django.core.cache import cache
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def seeded(db):
    call_command("seed_content", stdout=open("/dev/null", "w"))
    call_command("import_legacy_catalog", stdout=open("/dev/null", "w"))
    return True


@pytest.fixture
def make_user(db):
    def _make(role=rbac.CUSTOMER, email=None, mfa=True, **extra):
        email = email or f"{role}-{User.objects.count()}@example.test"
        u = User.objects.create_user(email=email, password=PASSWORD, role=role, email_verified=True, **extra)
        if role != rbac.CUSTOMER and mfa:
            import pyotp
            u.mfa_secret = pyotp.random_base32()
            u.mfa_enabled = True
            u.save()
        return u
    return _make


@pytest.fixture
def staff_client(client, make_user):
    def _login(role):
        user = make_user(role)
        client.force_login(user)
        return client, user
    return _login


@pytest.fixture
def product(db):
    cat = Category.objects.create(name="Grilles")
    p = Product.objects.create(name="Test Grille", sku="TG-1", price=Decimal("200.00"), category=cat,
                               status=Product.PUBLISHED, fits_any_vehicle=True, track_inventory=True)
    v = ProductVariant.objects.create(product=p, sku="TG-1", is_default=True, stock_on_hand=3)
    return p, v


@pytest.fixture
def shipping(db):
    zone = ShippingZone.objects.create(name="Australia")
    pickup = ShippingMethod.objects.create(name="Pickup", kind=ShippingMethod.PICKUP, zone=zone, base_rate=0)
    std = ShippingMethod.objects.create(name="Standard", kind=ShippingMethod.STANDARD, zone=zone,
                                        base_rate=Decimal("15.00"))
    return SimpleNamespace(pickup=pickup, standard=std)


class FakeStripe:
    """Stands in for stripe.StripeClient. Records calls; returns objects shaped like Stripe's."""

    def __init__(self):
        self.sessions_created = []
        self.refunds_created = []
        self.refund_status = "succeeded"
        outer = self

        class Sessions:
            def create(self, params, options=None):
                outer.sessions_created.append((params, options))
                n = len(outer.sessions_created)
                return SimpleNamespace(id=f"cs_test_{n}", url=f"https://checkout.stripe.com/c/pay/cs_test_{n}",
                                       livemode=False)

        class Refunds:
            def create(self, params, options=None):
                outer.refunds_created.append((params, options))
                return SimpleNamespace(id=f"re_test_{len(outer.refunds_created)}", status=outer.refund_status)

        self.v1 = SimpleNamespace(checkout=SimpleNamespace(sessions=Sessions()), refunds=Refunds())


@pytest.fixture
def fake_stripe(monkeypatch):
    fake = FakeStripe()
    from apps.payments import stripe_service
    monkeypatch.setattr(stripe_service, "client", lambda: fake)
    return fake


def signed_webhook(client, event):
    payload = json.dumps(event)
    ts = int(time.time())
    sig = hmac.new(settings.STRIPE_WEBHOOK_SECRET.encode(), f"{ts}.{payload}".encode(), hashlib.sha256).hexdigest()
    return client.post("/webhooks/stripe/", data=payload, content_type="application/json",
                       headers={"Stripe-Signature": f"t={ts},v1={sig}"})


def session_completed_event(order, payment, *, event_id="evt_1", amount=None, payment_status="paid"):
    from apps.payments.stripe_service import cents
    return {
        "id": event_id, "type": "checkout.session.completed", "livemode": False,
        "data": {"object": {
            "id": payment.stripe_checkout_session_id, "object": "checkout.session", "currency": "aud",
            "amount_total": cents(order.total) if amount is None else amount, "payment_status": payment_status,
            "payment_intent": "pi_test_123", "livemode": False,
            "metadata": {"order_id": str(order.pk), "order_number": order.number, "payment_id": str(payment.pk)},
        }},
    }
