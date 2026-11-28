import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.core import permissions as rbac
from apps.core.models import AU_STATES, TimeStamped


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("role", rbac.CUSTOMER)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role=rbac.OWNER)
        return self._create(email, password, **extra)

    def get_by_natural_key(self, email):
        return self.get(email__iexact=email)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=80, blank=True)
    last_name = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    role = models.CharField(max_length=32, choices=rbac.ROLE_CHOICES, default=rbac.CUSTOMER, db_index=True)
    is_active = models.BooleanField(default=True)
    # is_staff only grants Django's emergency /django-admin/; the dashboard uses `role`.
    is_staff = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    marketing_consent = models.BooleanField(default=False)
    marketing_consent_at = models.DateTimeField(null=True, blank=True)
    mfa_secret = models.CharField(max_length=64, blank=True)
    mfa_enabled = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    tags = models.ManyToManyField("accounts.CustomerTag", blank=True, related_name="users")

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

    @property
    def is_staff_member(self):
        return rbac.is_staff_member(self)

    def can(self, code):
        return rbac.has_perm(self, code)


class RecoveryCode(models.Model):
    """One-time backup codes for staff who lose their authenticator. Only the hash is stored."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recovery_codes")
    code_hash = models.CharField(max_length=128)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class CustomerTag(models.Model):
    name = models.CharField(max_length=40, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Address(TimeStamped):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=40, blank=True, help_text="e.g. Home, Work")
    full_name = models.CharField(max_length=120)
    company = models.CharField(max_length=120, blank=True)
    line1 = models.CharField("Street address", max_length=160)
    line2 = models.CharField("Apartment, unit, etc.", max_length=160, blank=True)
    suburb = models.CharField(max_length=80)
    state = models.CharField(max_length=3, choices=AU_STATES)
    postcode = models.CharField(max_length=4)
    country = models.CharField(max_length=2, default="AU")
    phone = models.CharField(max_length=40, blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.full_name}, {self.line1}, {self.suburb} {self.state} {self.postcode}"


class SavedVehicle(TimeStamped):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="vehicles")
    make = models.ForeignKey("vehicles.Make", on_delete=models.PROTECT)
    model = models.ForeignKey("vehicles.VehicleModel", on_delete=models.PROTECT)
    generation = models.ForeignKey("vehicles.Generation", null=True, blank=True, on_delete=models.SET_NULL)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    nickname = models.CharField(max_length=60, blank=True)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_primary", "-created_at"]

    def __str__(self):
        bits = [str(self.year) if self.year else "", self.make.name, self.model.name,
                f"({self.generation.name})" if self.generation else ""]
        return " ".join(b for b in bits if b)


class WishlistItem(TimeStamped):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wishlist")
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "product"], name="uniq_wishlist_item")]
        ordering = ["-created_at"]


class CustomerNote(TimeStamped):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="staff_notes")
    author = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+")
    body = models.TextField()

    class Meta:
        ordering = ["-created_at"]


class EmailToken(models.Model):
    """Single-use tokens for email verification."""

    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    purpose = models.CharField(max_length=20, default="verify")
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)
