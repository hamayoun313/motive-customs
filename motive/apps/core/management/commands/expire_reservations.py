"""Release stock held by abandoned checkouts. Schedule every 5–10 minutes (cron / platform scheduler)."""
from django.core.management.base import BaseCommand

from apps.inventory.services import expire_stale_reservations


class Command(BaseCommand):
    help = "Expire unpaid checkouts whose reservation window has passed and release their stock."

    def handle(self, *args, **opts):
        n = expire_stale_reservations()
        self.stdout.write(f"Expired {n} abandoned checkout{'s' if n != 1 else ''}.")
