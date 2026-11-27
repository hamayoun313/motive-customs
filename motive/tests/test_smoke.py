"""Every public page and every dashboard screen renders for a user allowed to see it."""
import re

import pytest
from django.urls import reverse

from apps.catalog.models import Product
from apps.core import permissions as rbac
from apps.dashboard.nav import NAV
from apps.dashboard.resources import REGISTRY

PUBLIC = ["/", "/shop/", "/vehicles/", "/vehicles/ford/", "/vehicles/ford/ranger/", "/services/",
          "/services/lighting-upgrades/", "/builds/", "/about/", "/contact/", "/quote/", "/customise/", "/faq/",
          "/news/", "/shipping/", "/returns/", "/privacy/", "/terms/", "/pages/warranty/", "/cart/",
          "/orders/track/", "/search/?q=w205", "/search/suggest/?q=hilux", "/vehicles/options/?make=ford",
          "/sitemap.xml", "/robots.txt", "/account/login/", "/account/register/", "/account/password-reset/",
          "/api/v1/products/", "/api/v1/categories/", "/api/v1/vehicles/makes/",
          "/api/v1/vehicles/makes/ford/models/"]


@pytest.mark.django_db
@pytest.mark.parametrize("path", PUBLIC)
def test_public_pages_render(client, seeded, path):
    r = client.get(path)
    assert r.status_code == 200, f"{path} → {r.status_code}"


@pytest.mark.django_db
def test_legacy_urls_redirect(client, seeded):
    for old in ["/shop.html", "/services.html", "/about.html", "/contact.html", "/quote.html", "/customise.html"]:
        r = client.get(old)
        assert r.status_code == 301, old


@pytest.mark.django_db
def test_unknown_page_is_404(client, seeded):
    assert client.get("/no-such-page/").status_code == 404


@pytest.mark.django_db
def test_every_published_product_page_renders(client, seeded):
    Product.objects.filter(status=Product.DRAFT).update(status=Product.PUBLISHED)
    for p in Product.objects.published():
        r = client.get(p.get_absolute_url())
        assert r.status_code == 200, p.slug


@pytest.mark.django_db
def test_draft_products_are_hidden(client, seeded):
    draft = Product.objects.filter(status=Product.DRAFT).first()
    assert draft is not None
    assert client.get(draft.get_absolute_url()).status_code == 404
    assert draft.name not in client.get("/shop/").content.decode()


@pytest.mark.django_db
def test_policy_pages_are_labelled_draft_and_noindex(client, seeded):
    body = client.get("/returns/").content.decode()
    assert "Draft" in body and "pending owner approval" in body
    assert "Australian Consumer Law" in body
    assert 'name="robots" content="noindex' in body


def _nav_urls():
    out = []
    for _, items in NAV:
        for label, name, args, perm, key in items:
            out.append(reverse(name, args=args))
    return out


@pytest.mark.django_db
def test_owner_can_open_every_dashboard_screen(staff_client, seeded):
    client, user = staff_client(rbac.OWNER)
    for url in _nav_urls():
        r = client.get(url)
        assert r.status_code == 200, f"{url} → {r.status_code}"
    for key in REGISTRY:
        r = client.get(reverse("dashboard:resource_new", args=[key]))
        assert r.status_code in (200, 404), key
        obj = REGISTRY[key].model.objects.first()
        if obj:
            assert client.get(reverse("dashboard:resource_edit", args=[key, obj.pk])).status_code == 200, key
    for name in ("product_new", "quote_new", "project_new", "staff_new"):
        assert client.get(reverse(f"dashboard:{name}")).status_code == 200, name
    p = Product.objects.first()
    assert client.get(reverse("dashboard:product_edit", args=[p.pk])).status_code == 200
    assert client.get(reverse("dashboard:products_import")).status_code == 200
    assert client.get(reverse("dashboard:analytics") + "?days=7").status_code == 200


@pytest.mark.django_db
def test_dashboard_pages_contain_no_inline_scripts(staff_client, seeded):
    """The CSP forbids inline JS; make sure templates don't rely on it."""
    client, _ = staff_client(rbac.OWNER)
    for url in _nav_urls():
        html = client.get(url).content.decode()
        assert not re.search(r"\son(click|change|submit|load)=", html), url
        assert not re.search(r"<script>(?!\s*</script>)", html), url
