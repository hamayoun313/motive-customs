from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse

from apps.core.permissions import has_perm


def staff_required(perm="dashboard.view"):
    """Gate a dashboard view: signed in, staff role, two-step verification enrolled, and holds `perm`."""

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path(), reverse("accounts:login"))
            if not user.is_staff_member or not user.is_active:
                raise PermissionDenied
            if settings.STAFF_REQUIRE_MFA and not user.mfa_enabled:
                messages.warning(request, "Turn on two-step verification to use the staff dashboard.")
                return redirect(reverse("accounts:security") + "?next=" + request.path)
            perms = perm if isinstance(perm, (list, tuple)) else [perm]
            if not all(has_perm(user, p) for p in perms):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        wrapped.required_perm = perm
        return wrapped

    return decorator


def require(request, perm):
    if not has_perm(request.user, perm):
        raise PermissionDenied
