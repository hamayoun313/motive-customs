from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "storefront"


def legacy(old, new):
    return path(old, RedirectView.as_view(url=new, permanent=True, query_string=True))


urlpatterns = [
    path("", views.home, name="home"),
    path("shop/", views.shop, name="shop"),
    path("shop/category/<slug:category_slug>/", views.shop, name="category"),
    path("products/<slug:slug>/", views.product_detail, name="product"),
    path("products/<slug:slug>/review/", views.submit_review, name="product_review"),
    path("search/", views.search_view, name="search"),
    path("search/suggest/", views.search_suggest, name="search_suggest"),
    path("vehicles/", views.vehicles, name="vehicles"),
    path("vehicles/options/", views.vehicle_options, name="vehicle_options"),
    path("vehicles/<slug:make_slug>/", views.vehicle_make, name="vehicle_make"),
    path("vehicles/<slug:make_slug>/<slug:model_slug>/", views.vehicle_products, name="vehicle_products"),
    path("services/", views.services, name="services"),
    path("services/<slug:slug>/", views.service_detail, name="service"),
    path("builds/", views.builds, name="builds"),
    path("builds/<slug:slug>/", views.project_detail, name="project"),
    path("about/", views.page, {"slug": "about"}, name="about"),
    path("contact/", views.contact, name="contact"),
    path("quote/", views.quote, name="quote"),
    path("customise/", views.customise, name="customise"),
    path("thank-you/", views.enquiry_thanks, name="enquiry_thanks"),
    path("faq/", views.faq, name="faq"),
    path("news/", views.news, name="news"),
    path("news/<slug:slug>/", views.article, name="article"),
    path("pages/<slug:slug>/", views.page, name="page"),
    path("shipping/", views.page, {"slug": "shipping"}, name="shipping"),
    path("returns/", views.page, {"slug": "returns"}, name="returns"),
    path("privacy/", views.page, {"slug": "privacy"}, name="privacy"),
    path("terms/", views.page, {"slug": "terms"}, name="terms"),
    path("newsletter/", views.newsletter, name="newsletter"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/data/", views.cart_json, name="cart_json"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("cart/remove/", views.cart_remove, name="cart_remove"),
    path("cart/discount/", views.cart_discount, name="cart_discount"),
    path("checkout/", views.checkout, name="checkout"),
    path("checkout/quote/", views.checkout_quote, name="checkout_quote"),
    path("checkout/complete/<uuid:token>/", views.checkout_complete, name="checkout_complete"),
    path("checkout/cancelled/<uuid:token>/", views.checkout_cancelled, name="checkout_cancelled"),
    path("orders/track/", views.order_track, name="order_track"),
    path("orders/<uuid:token>/", views.order_status, name="order_status"),
    path("orders/<uuid:token>/status.json", views.order_status_json, name="order_status_json"),
    path("orders/<uuid:token>/pay/", views.order_pay, name="order_pay"),
    path("quotes/<uuid:token>/", views.quote_view, name="quote_view"),
    path("robots.txt", views.robots_txt, name="robots"),
    # Original static-site URLs (keep indexed links working)
    legacy("index.html", "/"),
    path("shop.html", views.legacy_shop),
    legacy("services.html", "/services/"),
    legacy("about.html", "/about/"),
    legacy("contact.html", "/contact/"),
    legacy("quote.html", "/quote/"),
    legacy("customise.html", "/customise/"),
    legacy("admin.html", "/dashboard/"),
]
