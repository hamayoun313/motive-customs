"""Server-side role enforcement for the dashboard and API."""
import pytest
from django.urls import reverse

from apps.core import permissions as rbac


@pytest.mark.django_db
def test_anonymous_is_sent_to_login(client):
    r = client.get("/dashboard/")
    assert r.status_code == 302 and "/account/login/" in r["Location"]


@pytest.mark.django_db
def test_customer_cannot_open_dashboard(client, make_user):
    client.force_login(make_user(rbac.CUSTOMER))
    assert client.get("/dashboard/").status_code == 403


@pytest.mark.django_db
def test_staff_without_mfa_is_sent_to_enrol(client, make_user):
    client.force_login(make_user(rbac.ADMINISTRATOR, mfa=False))
    r = client.get("/dashboard/orders/")
    assert r.status_code == 302 and "/account/security/" in r["Location"]


@pytest.mark.django_db
@pytest.mark.parametrize("role,url,allowed", [
    (rbac.CONTENT_EDITOR, "/dashboard/orders/", False),
    (rbac.CONTENT_EDITOR, "/dashboard/manage/pages/", True),
    (rbac.CONTENT_EDITOR, "/dashboard/staff/", False),
    (rbac.CONTENT_EDITOR, "/dashboard/settings/", False),
    (rbac.FULFILMENT, "/dashboard/orders/", True),
    (rbac.FULFILMENT, "/dashboard/payments/", False),
    (rbac.FULFILMENT, "/dashboard/analytics/", False),
    (rbac.INVENTORY_MANAGER, "/dashboard/inventory/", True),
    (rbac.INVENTORY_MANAGER, "/dashboard/customers/", False),
    (rbac.SUPPORT, "/dashboard/customers/", True),
    (rbac.SUPPORT, "/dashboard/staff/", False),
    (rbac.SALES_MANAGER, "/dashboard/analytics/", True),
    (rbac.ADMINISTRATOR, "/dashboard/staff/", False),
    (rbac.ADMINISTRATOR, "/dashboard/settings/", True),
    (rbac.OWNER, "/dashboard/staff/", True),
    (rbac.OWNER, "/dashboard/audit/", True),
])
def test_role_matrix(client, make_user, seeded, role, url, allowed):
    client.force_login(make_user(role))
    r = client.get(url)
    assert (r.status_code == 200) == allowed, f"{role} {url} → {r.status_code}"
    if not allowed:
        assert r.status_code == 403


@pytest.mark.django_db
def test_nav_only_lists_permitted_screens(client, make_user, seeded):
    client.force_login(make_user(rbac.CONTENT_EDITOR))
    html = client.get("/dashboard/").content.decode()
    assert reverse("dashboard:orders") not in html
    assert reverse("dashboard:staff") not in html
    assert reverse("dashboard:media") in html


@pytest.mark.django_db
def test_only_owners_manage_staff(client, make_user):
    from apps.accounts.models import User
    client.force_login(make_user(rbac.ADMINISTRATOR))
    r = client.post("/dashboard/staff/new/", {"email": "new@example.test", "first_name": "N", "last_name": "O",
                                              "phone": "", "role": rbac.OWNER, "is_active": "on"})
    assert r.status_code == 403
    assert not User.objects.filter(email="new@example.test").exists()


@pytest.mark.django_db
def test_owner_cannot_demote_last_owner(client, make_user):
    owner = make_user(rbac.OWNER)
    client.force_login(owner)
    r = client.post(f"/dashboard/staff/{owner.pk}/", {"email": owner.email, "first_name": "O", "last_name": "W",
                                                      "phone": "", "role": rbac.SUPPORT, "is_active": "on"})
    owner.refresh_from_db()
    assert owner.role == rbac.OWNER


@pytest.mark.django_db
def test_staff_cannot_change_own_role(client, make_user):
    make_user(rbac.OWNER)
    second = make_user(rbac.OWNER)
    client.force_login(second)
    client.post(f"/dashboard/staff/{second.pk}/", {"email": second.email, "first_name": "S", "last_name": "O",
                                                   "phone": "", "role": rbac.SUPPORT, "is_active": "on"})
    second.refresh_from_db()
    assert second.role == rbac.OWNER and second.is_active


@pytest.mark.django_db
def test_owner_can_change_another_staff_role(client, make_user):
    owner = make_user(rbac.OWNER)
    support = make_user(rbac.SUPPORT)
    client.force_login(owner)
    r = client.post(f"/dashboard/staff/{support.pk}/", {"email": support.email, "first_name": "S", "last_name": "U",
                                                        "phone": "", "role": rbac.FULFILMENT, "is_active": "on"})
    assert r.status_code == 302
    support.refresh_from_db()
    assert support.role == rbac.FULFILMENT


@pytest.mark.django_db
def test_staff_api_requires_permission(client, make_user):
    assert client.get("/api/v1/staff/orders/").status_code in (401, 403)
    client.force_login(make_user(rbac.CONTENT_EDITOR))
    assert client.get("/api/v1/staff/orders/").status_code == 403
    client.force_login(make_user(rbac.FULFILMENT))
    assert client.get("/api/v1/staff/orders/").status_code == 200


@pytest.mark.django_db
def test_django_admin_login_goes_through_mfa_login(client, make_user):
    r = client.get("/django-admin/")
    assert r.status_code == 302
    r = client.get(r["Location"])
    assert r.status_code == 302 and r["Location"].startswith("/account/login/")
    r = client.post("/django-admin/login/", {"username": "x@example.test", "password": "x"})
    assert r.status_code == 302 and r["Location"].startswith("/account/login/")
    client.force_login(make_user(rbac.OWNER))  # role owner, but not a Django superuser
    assert client.get("/django-admin/").status_code in (302, 403)


@pytest.mark.django_db
def test_api_docs_staff_only(client, make_user):
    assert client.get("/api/v1/schema/").status_code in (401, 403)
    client.force_login(make_user(rbac.OWNER))
    assert client.get("/api/v1/schema/").status_code == 200
