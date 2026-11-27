"""Time-based one-time passwords (TOTP) for staff accounts."""
import pyotp
import segno
from django.core.cache import cache

ISSUER = "Motive Customs"


def new_secret():
    return pyotp.random_base32()


def provisioning_uri(user, secret):
    return pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=ISSUER)


def qr_svg(uri):
    return segno.make(uri, error="m").svg_inline(scale=5, dark="#0b0b0d", light="#f5f5f5")


def verify(secret, code, user_id=None):
    """Check a 6-digit code, allowing one step of clock drift. Each code works once."""
    code = "".join(c for c in str(code or "") if c.isdigit())
    if not secret or len(code) != 6:
        return False
    if not pyotp.TOTP(secret).verify(code, valid_window=1):
        return False
    if user_id is not None:
        # Reject replay of the same code within its validity window.
        if not cache.add(f"mfa-used:{user_id}:{code}", 1, 120):
            return False
    return True
