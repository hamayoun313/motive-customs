from django.core.cache import cache

from apps.commerce.cart import get_cart, item_count
from apps.content.models import Announcement, NavLink, Page

DEFAULT_HEADER = [("Shop", "/shop/"), ("Vehicles", "/vehicles/"), ("Services", "/services/"),
                  ("Builds", "/builds/"), ("About", "/about/"), ("Contact", "/contact/")]

FOOTER_TITLES = {NavLink.FOOTER_SHOP: "Shop", NavLink.FOOTER_COMPANY: "Company", NavLink.FOOTER_HELP: "Help"}


class _Link:
    def __init__(self, label, url, open_in_new_tab=False):
        self.label, self.url, self.open_in_new_tab = label, url, open_in_new_tab


def _nav():
    data = cache.get("nav_v1")
    if data is None:
        links = list(NavLink.objects.filter(is_active=True))
        header = [l for l in links if l.location == NavLink.HEADER] or [_Link(a, b) for a, b in DEFAULT_HEADER]
        cols = []
        for loc in (NavLink.FOOTER_SHOP, NavLink.FOOTER_COMPANY, NavLink.FOOTER_HELP):
            items = [l for l in links if l.location == loc]
            if loc == NavLink.FOOTER_HELP and not items:
                items = [_Link(p.title, p.get_absolute_url()) for p in Page.objects.published().filter(show_in_footer=True)]
            if items:
                cols.append({"title": FOOTER_TITLES[loc], "links": items})
        data = {"header": header, "footer": cols}
        cache.set("nav_v1", data, 60)
    return data


def storefront(request):
    if request.path.startswith(("/dashboard", "/api/", "/django-admin")):
        return {}
    nav = _nav()
    cart = get_cart(request) if hasattr(request, "session") else None
    return {
        "nav_header": nav["header"],
        "footer_columns": nav["footer"],
        "announcement": Announcement.current(),
        "cart_count": item_count(cart),
    }
