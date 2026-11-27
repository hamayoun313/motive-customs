"""DEVELOPMENT/TEST DATA ONLY. Refuses to run in staging or production.

Creates one clearly-labelled test account per staff role plus a test customer, gives the imported
legacy products test stock and publishes them so the storefront can be exercised locally. Every
record it creates uses the reserved .test email domain or is marked as a sample, so it can never be
mistaken for real business data.
"""
import secrets

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.core import permissions as rbac
from apps.inventory import services as inventory
from apps.inventory.models import StockMovement

TEST_DOMAIN = "motive.test"


class Command(BaseCommand):
    help = "Load development/test data (blocked outside development and test environments)."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password for all test accounts (default: random, printed once)")
        parser.add_argument("--stock", type=int, default=5, help="Test stock per imported option")

    def handle(self, *args, password=None, stock=5, **opts):
        if settings.ENVIRONMENT not in ("development", "test"):
            raise CommandError(f"seed_dev is disabled in the '{settings.ENVIRONMENT}' environment.")
        password = password or secrets.token_urlsafe(12)
        call_command("seed_content")
        call_command("import_legacy_catalog")
        with transaction.atomic():
            accounts = []
            for role, label in rbac.ROLE_CHOICES:
                email = f"{role}@{TEST_DOMAIN}"
                user, created = User.objects.get_or_create(email=email, defaults={
                    "first_name": "Test", "last_name": label, "role": role, "email_verified": True})
                if created:
                    user.set_password(password)
                    user.save()
                accounts.append((email, label, created))
            for p in Product.objects.filter(legacy_id__gt="", status=Product.DRAFT, price__isnull=False):
                for v in p.variants.all():
                    if v.stock_on_hand == 0:
                        inventory.adjust_stock(v.pk, set_to=stock, reason=StockMovement.ADJUSTMENT,
                                               note="DEV TEST STOCK — not real inventory")
                p.status = Product.PUBLISHED
                p.save()
        self.stdout.write(self.style.WARNING("DEVELOPMENT DATA — test accounts (not for production):"))
        for email, label, created in accounts:
            self.stdout.write(f"  {label:<20} {email}{'' if created else '  (already existed, password unchanged)'}")
        if any(c for _, _, c in accounts):
            self.stdout.write(f"  Password for new accounts: {password}")
        self.stdout.write("Staff accounts must enrol an authenticator app on first sign-in "
                          "(set STAFF_REQUIRE_MFA=false in .env to skip this locally).")
