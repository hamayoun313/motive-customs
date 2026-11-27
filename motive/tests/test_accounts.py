import pyotp
import pytest

from apps.accounts.models import User
from apps.core import permissions as rbac

from .conftest import PASSWORD


@pytest.mark.django_db
def test_customer_registration_sends_welcome(client, mailoutbox):
    r = client.post("/account/register/", {"email": "new@example.test", "first_name": "New", "last_name": "Person",
                                           "password1": PASSWORD, "password2": PASSWORD})
    assert r.status_code == 302
    u = User.objects.get(email="new@example.test")
    assert u.role == rbac.CUSTOMER and not u.email_verified
    assert len(mailoutbox) == 1 and "/account/verify/" in mailoutbox[0].body


@pytest.mark.django_db
def test_login_and_logout(client, make_user):
    u = make_user(rbac.CUSTOMER, email="c@example.test")
    r = client.post("/account/login/", {"email": "c@example.test", "password": PASSWORD})
    assert r.status_code == 302
    assert client.get("/account/").status_code == 200
    assert client.get("/account/logout/").status_code == 405
    client.post("/account/logout/")
    assert client.get("/account/").status_code == 302


@pytest.mark.django_db
def test_staff_login_requires_totp(client, make_user):
    u = make_user(rbac.OWNER, email="o@example.test")
    r = client.post("/account/login/", {"email": "o@example.test", "password": PASSWORD})
    assert r.status_code == 302 and r["Location"] == "/account/login/verify/"
    assert client.get("/dashboard/").status_code == 302  # not signed in yet
    r = client.post("/account/login/verify/", {"code": "000000"})
    assert client.get("/dashboard/").status_code == 302
    code = pyotp.TOTP(u.mfa_secret).now()
    r = client.post("/account/login/verify/", {"code": code})
    assert r.status_code == 302
    assert client.get("/dashboard/").status_code == 200


@pytest.mark.django_db
def test_totp_code_cannot_be_replayed(client, make_user):
    u = make_user(rbac.OWNER, email="o2@example.test")
    code = pyotp.TOTP(u.mfa_secret).now()
    client.post("/account/login/", {"email": "o2@example.test", "password": PASSWORD})
    client.post("/account/login/verify/", {"code": code})
    assert client.get("/dashboard/").status_code == 200
    client.post("/account/logout/")
    client.post("/account/login/", {"email": "o2@example.test", "password": PASSWORD})
    client.post("/account/login/verify/", {"code": code})
    assert client.get("/dashboard/").status_code == 302


@pytest.mark.django_db
def test_login_rate_limited(client, make_user):
    make_user(rbac.CUSTOMER, email="r@example.test")
    for _ in range(10):
        client.post("/account/login/", {"email": "r@example.test", "password": "wrong"})
    r = client.post("/account/login/", {"email": "r@example.test", "password": PASSWORD})
    assert r.status_code == 200 and "Too many" in r.content.decode()


@pytest.mark.django_db
def test_password_reset_email(client, make_user, mailoutbox):
    make_user(rbac.CUSTOMER, email="p@example.test")
    client.post("/account/password-reset/", {"email": "p@example.test"})
    assert len(mailoutbox) == 1 and "/account/reset/" in mailoutbox[0].body
    # Unknown email: same response, no email (no account enumeration).
    r = client.post("/account/password-reset/", {"email": "nobody@example.test"})
    assert r.status_code == 302 and len(mailoutbox) == 1


@pytest.mark.django_db
def test_customer_only_sees_own_orders(client, make_user):
    from apps.commerce.models import Order
    a = make_user(rbac.CUSTOMER, email="a@example.test")
    b = make_user(rbac.CUSTOMER, email="b@example.test")
    o = Order.objects.create(checkout_key="k1", user=b, email=b.email, first_name="B", last_name="B", total=10)
    client.force_login(a)
    assert client.get(f"/account/orders/{o.number}/").status_code == 404
    client.force_login(b)
    assert client.get(f"/account/orders/{o.number}/").status_code == 200


@pytest.mark.django_db
def test_new_staff_gets_set_password_email(client, make_user, mailoutbox):
    client.force_login(make_user(rbac.OWNER))
    r = client.post("/dashboard/staff/new/", {"email": "fit@example.test", "first_name": "Fit", "last_name": "Ter",
                                              "phone": "", "role": rbac.FULFILMENT, "is_active": "on"})
    assert r.status_code == 302
    u = User.objects.get(email="fit@example.test")
    assert not u.has_usable_password() and u.role == rbac.FULFILMENT
    assert any("fit@example.test" in m.to and "/account/reset/" in m.body for m in mailoutbox)
