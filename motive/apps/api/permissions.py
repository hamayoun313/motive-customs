from rest_framework.permissions import BasePermission

from apps.core.permissions import has_perm, is_staff_member


class StaffPermission(BasePermission):
    """Require a staff role holding `required_perm` (set on the view). Staff MFA is enforced
    for session logins by the dashboard; API tokens are only issued to staff by an owner."""

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and is_staff_member(user)):
            return False
        code = getattr(view, "required_perm", "dashboard.view")
        return has_perm(user, code)


class IsStaff(StaffPermission):
    pass
