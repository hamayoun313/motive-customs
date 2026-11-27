"""Create (or promote) the business owner account.

The password is typed interactively and never stored in code, settings or shell history. With
--invite, no password is set and a one-time set-password link is emailed instead.
"""
import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.core import audit
from apps.core import permissions as rbac


class Command(BaseCommand):
    help = "Create or promote the Owner account (prompts for password; nothing is hardcoded)."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--first-name", default="")
        parser.add_argument("--last-name", default="")
        parser.add_argument("--invite", action="store_true", help="Email a set-password link instead of prompting")

    def handle(self, *args, email, first_name, last_name, invite, **opts):
        email = email.strip().lower()
        user = User.objects.filter(email=email).first()
        password = None
        if not invite and (user is None or not user.has_usable_password()):
            password = getpass.getpass("Password: ")
            if password != getpass.getpass("Password (again): "):
                raise CommandError("Passwords don't match.")
            try:
                validate_password(password, user)
            except ValidationError as e:
                raise CommandError(" ".join(e.messages))
        with transaction.atomic():
            created = user is None
            if created:
                user = User(email=email)
            user.first_name = first_name or user.first_name
            user.last_name = last_name or user.last_name
            user.role = rbac.OWNER
            user.is_active = True
            user.email_verified = True
            if password:
                user.set_password(password)
            elif created:
                user.set_unusable_password()
            user.save()
            audit.log("staff.owner_created" if created else "staff.owner_promoted", actor=None, target=user,
                      summary=f"Owner account {'created' if created else 'promoted'} via command line: {email}")
        if invite:
            from apps.dashboard.views_ops import _send_set_password
            log = _send_set_password(user)
            self.stdout.write(f"Set-password email: {log.get_status_display()}")
        self.stdout.write(self.style.SUCCESS(
            f"Owner {'created' if created else 'updated'}: {email}. Two-step verification is set up at first sign-in."))
