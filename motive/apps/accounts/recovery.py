"""One-time recovery codes. Plaintext is shown once, then only a password hash is kept."""
import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

from .models import RecoveryCode


def generate(user, count=8):
    user.recovery_codes.all().delete()
    shown = []
    for _ in range(count):
        raw = secrets.token_hex(5).upper()
        RecoveryCode.objects.create(user=user, code_hash=make_password(raw))
        shown.append(f"{raw[:5]}-{raw[5:]}")
    return shown


def consume(user, code):
    raw = "".join(c for c in str(code or "").upper() if c.isalnum())
    if len(raw) != 10:
        return False
    for row in user.recovery_codes.filter(used_at__isnull=True):
        if check_password(raw, row.code_hash):
            row.used_at = timezone.now()
            row.save(update_fields=["used_at"])
            return True
    return False
