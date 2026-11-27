from .models import AuditLog


def client_ip(request):
    if request is None:
        return None
    # Only trust X-Forwarded-For's first hop when behind a configured proxy (see DEPLOYMENT.md).
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    ip = fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")
    return ip or None


def log(action, *, request=None, actor=None, target=None, summary="", data=None):
    if actor is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        actor = request.user
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target.__class__.__name__ if target is not None else "",
        target_id=str(getattr(target, "pk", "") or "") if target is not None else "",
        summary=summary[:300],
        data=data or {},
        ip_address=client_ip(request),
    )
