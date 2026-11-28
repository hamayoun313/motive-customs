"""Email a cart reminder to customers who opted in and left items behind.

Run every hour. Guests and anyone who didn't tick marketing consent are never emailed.
Each open cart is reminded once.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.commerce.models import Cart
from apps.notifications import emails
from apps.notifications.models import EmailLog


class Command(BaseCommand):
    help = "Email one reminder for abandoned carts belonging to customers who opted in."

    def add_arguments(self, parser):
        parser.add_argument("--hours", type=int, default=2, help="Cart must be idle at least this long")

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(hours=options["hours"])
        carts = (Cart.objects.filter(status=Cart.OPEN, recovery_sent_at__isnull=True, updated_at__lt=cutoff,
                                     user__marketing_consent=True, user__is_active=True)
                 .select_related("user").prefetch_related("items__variant__product"))
        sent = 0
        for cart in carts:
            lines = [i for i in cart.items.all() if i.variant_id and i.variant.product_id]
            if not lines:
                continue
            log = emails.cart_reminder(cart, lines)
            if log.status != EmailLog.HANDED_OFF:
                self.stdout.write(f"{cart.user.email}: {log.get_status_display()} — will retry")
                continue
            cart.recovery_sent_at = timezone.now()
            cart.save(update_fields=["recovery_sent_at"])
            sent += 1
            self.stdout.write(f"{cart.user.email}: {log.get_status_display()}")
        self.stdout.write(f"Sent {sent} cart reminder{'s' if sent != 1 else ''}.")
