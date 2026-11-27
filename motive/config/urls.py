from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.static import serve

from apps.payments.views import stripe_webhook
from apps.storefront.sitemaps import SITEMAPS

handler404 = "apps.storefront.views.error_404"
handler500 = "apps.storefront.views.error_500"


def _admin_login(request, extra_context=None):
    # Django admin's own login form has no TOTP step or rate limiting; use the site's login instead.
    from django.contrib.auth.views import redirect_to_login
    from django.core.exceptions import PermissionDenied

    if request.user.is_authenticated:
        raise PermissionDenied
    return redirect_to_login(request.GET.get("next") or request.get_full_path(), "accounts:login")


admin.site.login = _admin_login

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("dashboard/", include("apps.dashboard.urls")),
    path("account/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.api.urls")),
    path("webhooks/stripe/", stripe_webhook, name="stripe_webhook"),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("", include("apps.storefront.urls")),
]

if settings.DEBUG or settings.ENVIRONMENT == "development":
    urlpatterns += [path("media/<path:path>", serve, {"document_root": settings.MEDIA_ROOT})]
