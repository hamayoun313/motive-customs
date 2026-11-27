import json
import re
from decimal import Decimal

from django import template
from django.conf import settings
from django.templatetags.static import static
from django.utils.html import format_html, json_script
from django.utils.safestring import mark_safe

from apps.core.models import BusinessSettings
from apps.core.text import render_rich_text

register = template.Library()

ICONS = {
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    "bag": '<path d="M5 8h14l-1 13H6z"/><path d="M9 8V6a3 3 0 016 0v2"/>',
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "x": '<path d="M18 6L6 18M6 6l12 12"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "heart": '<path d="M12 21s-7-4.5-9.5-9A5.5 5.5 0 0112 6a5.5 5.5 0 019.5 6c-2.5 4.5-9.5 9-9.5 9z"/>',
    "car": '<path d="M3 13l2-5a2 2 0 012-1h10a2 2 0 012 1l2 5v5h-3v-2H6v2H3z"/><circle cx="7.5" cy="13.5" r="1.2"/><circle cx="16.5" cy="13.5" r="1.2"/>',
    "truck": '<path d="M2 6h11v10H2zM13 10h5l3 3v3h-8z"/><circle cx="6" cy="18" r="1.6"/><circle cx="17" cy="18" r="1.6"/>',
    "tool": '<path d="M14.7 6.3a4 4 0 00-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 005.4-5.4l-2.5 2.5-2.5-.5-.5-2.5z"/>',
    "shield": '<path d="M12 2l8 4v6c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/>',
    "pin": '<path d="M21 10c0 7-9 12-9 12s-9-5-9-12a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/>',
    "phone": '<path d="M22 16.9v3a2 2 0 01-2.2 2 19.8 19.8 0 01-8.6-3.1 19.5 19.5 0 01-6-6A19.8 19.8 0 012.1 4.1 2 2 0 014.1 2h3a2 2 0 012 1.7c.1.9.3 1.8.6 2.7a2 2 0 01-.5 2.1L7.9 9.9a16 16 0 006 6l1.4-1.4a2 2 0 012.1-.5c.9.3 1.8.5 2.7.6a2 2 0 011.9 2.3z"/>',
    "mail": '<path d="M4 4h16v16H4z"/><path d="M4 7l8 6 8-6"/>',
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1"/>',
    "facebook": '<path d="M15 3h-2a4 4 0 00-4 4v3H7v4h2v7h4v-7h3l1-4h-4V7a1 1 0 011-1h3z"/>',
    "tiktok": '<path d="M14 3v11.5a3.5 3.5 0 11-3.5-3.5"/><path d="M14 3c.4 2.6 2.2 4.4 5 4.6"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "minus": '<path d="M5 12h14"/>',
    "zoom": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5M11 8v6M8 11h6"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "alert": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
}


@register.simple_tag
def icon(name, cls=""):
    path = ICONS.get(name, "")
    return format_html('<svg class="ico {}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
                       'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>', cls, mark_safe(path))


@register.filter
def money(value):
    if value is None or value == "":
        return ""
    value = Decimal(value)
    if value == value.to_integral_value():
        return f"${value:,.0f}"
    return f"${value:,.2f}"


@register.filter
def money2(value):
    if value is None or value == "":
        return ""
    return f"${Decimal(value):,.2f}"


@register.filter
def tel_href(value):
    digits = re.sub(r"[^\d+]", "", value or "")
    if digits.startswith("0"):
        digits = "+61" + digits[1:]
    return digits


@register.filter
def is_active(url, path):
    if not url or not path:
        return False
    if url == "/":
        return path == "/"
    return path.startswith(url)


@register.filter
def rich(text):
    return render_rich_text(text)


_EMPH = re.compile(r"\*(.+?)\*")


@register.filter
def headline(text):
    """Escape, then *word* → <em> (silver accent) and line breaks → <br>."""
    from django.utils.html import escape
    s = escape(text or "")
    s = _EMPH.sub(r"<em>\1</em>", s)
    return mark_safe(s.replace("\r\n", "\n").replace("\n", "<br>"))


@register.filter
def headline_accent(text):
    from django.utils.html import escape
    s = escape(text or "")
    return mark_safe(_EMPH.sub(r'<span class="accent">\1</span>', s).replace("\n", "<br>"))


@register.filter
def get_item(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


AVAILABILITY_LABELS = {
    "in_stock": ("In stock", "ok"),
    "low_stock": ("Low stock", "warn"),
    "backorder": ("Available on backorder", "warn"),
    "made_to_order": ("Made / sourced to order", "info"),
    "out_of_stock": ("Out of stock", "bad"),
    "enquire": ("Price on request", "info"),
}


@register.simple_tag
def availability_badge(product):
    label, tone = AVAILABILITY_LABELS.get(product.availability, ("", ""))
    return format_html('<span class="stock-pill stock-{}">{}</span>', tone, label)


def _jsonld(data):
    return mark_safe('<script type="application/ld+json">' +
                     json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>")


@register.simple_tag
def organisation_jsonld():
    b = BusinessSettings.load()
    data = {
        "@context": "https://schema.org", "@type": "AutoPartsStore", "name": b.business_name,
        "url": settings.SITE_URL, "logo": settings.SITE_URL + static("images/logo.jpg"),
    }
    if b.phone:
        data["telephone"] = b.phone
    if b.address_line1:
        data["address"] = {"@type": "PostalAddress", "streetAddress": b.address_line1,
                           "addressLocality": b.suburb, "addressRegion": b.state, "postalCode": b.postcode,
                           "addressCountry": "AU"}
    same = [u for u in [b.instagram_url, b.facebook_url, b.tiktok_url] if u]
    if same:
        data["sameAs"] = same
    return _jsonld(data)


@register.simple_tag
def product_jsonld(product):
    data = {
        "@context": "https://schema.org", "@type": "Product", "name": product.name, "sku": product.sku,
        "description": product.short_description or product.description[:300],
        "url": settings.SITE_URL + product.get_absolute_url(),
        "image": [settings.SITE_URL + i.url if i.url.startswith("/") else i.url for i in product.images.all()][:6],
    }
    if product.brand:
        data["brand"] = {"@type": "Brand", "name": product.brand.name}
    if product.current_price is not None and product.purchase_type != "quote_only":
        avail = {"in_stock": "InStock", "low_stock": "LimitedAvailability", "backorder": "BackOrder",
                 "made_to_order": "PreOrder", "out_of_stock": "OutOfStock"}.get(product.availability, "InStock")
        data["offers"] = {"@type": "Offer", "priceCurrency": "AUD", "price": str(product.current_price),
                          "availability": f"https://schema.org/{avail}",
                          "url": settings.SITE_URL + product.get_absolute_url()}
    return _jsonld(data)


@register.simple_tag
def breadcrumb_jsonld(crumbs):
    items = [{"@type": "ListItem", "position": i + 1, "name": name,
              **({"item": settings.SITE_URL + url} if url else {})} for i, (name, url) in enumerate(crumbs)]
    return _jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items})


@register.inclusion_tag("storefront/partials/breadcrumbs.html")
def breadcrumbs(crumbs):
    return {"crumbs": crumbs}


@register.simple_tag
def json_data(value, element_id):
    return json_script(value, element_id)


@register.simple_tag(takes_context=True)
def query_with(context, **kwargs):
    """Rebuild the current query string with some params replaced."""
    params = context["request"].GET.copy()
    for k, v in kwargs.items():
        if v in (None, ""):
            params.pop(k, None)
        else:
            params[k] = v
    if "page" not in kwargs:
        params.pop("page", None)
    qs = params.urlencode()
    return f"?{qs}" if qs else "?"
