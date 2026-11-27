import json
import logging

import stripe
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import stripe_service

logger = logging.getLogger(__name__)


@csrf_exempt  # Authenticated by Stripe's signature instead of a CSRF token.
@require_POST
def stripe_webhook(request):
    payload = request.body
    sig = request.headers.get("Stripe-Signature", "")
    try:
        stripe_service.verify_event(payload, sig)
    except stripe_service.PaymentConfigError:
        logger.error("Stripe webhook received but STRIPE_WEBHOOK_SECRET is not set")
        return HttpResponse(status=503)
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse(status=400)
    event = json.loads(payload)
    if event.get("livemode") and not stripe_service.settings.STRIPE_ALLOW_LIVE_MODE:
        logger.error("Live-mode Stripe event %s rejected: live mode not enabled", event.get("id"))
        return HttpResponse(status=400)
    try:
        stripe_service.handle_event(event)
    except Exception:
        return HttpResponse(status=500)
    return HttpResponse(status=200)
