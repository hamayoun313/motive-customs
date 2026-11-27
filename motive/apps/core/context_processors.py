from django.conf import settings

from .models import BusinessSettings
from .permissions import is_staff_member, user_permissions


def site(request):
    user = getattr(request, "user", None)
    ctx = {
        "business": BusinessSettings.load(),
        "SITE_URL": settings.SITE_URL,
        "ENVIRONMENT": settings.ENVIRONMENT,
        "is_staff_member": is_staff_member(user) if user else False,
    }
    if request.path.startswith("/dashboard") and user is not None and is_staff_member(user):
        from apps.dashboard.nav import nav_for

        ctx["perms_codes"] = user_permissions(user)
        ctx["dash_nav"] = nav_for(user)
    return ctx
