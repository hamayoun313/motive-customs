from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db import models


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


AU_STATES = [
    ("VIC", "Victoria"), ("NSW", "New South Wales"), ("QLD", "Queensland"), ("WA", "Western Australia"),
    ("SA", "South Australia"), ("TAS", "Tasmania"), ("ACT", "Australian Capital Territory"),
    ("NT", "Northern Territory"),
]


class BusinessSettings(models.Model):
    """Singleton holding business details. Values the owner has not confirmed stay blank."""

    CACHE_KEY = "business_settings_v1"

    business_name = models.CharField(max_length=120, default="Motive Customs")
    legal_name = models.CharField(max_length=160, blank=True, help_text="Registered business/entity name")
    abn = models.CharField("ABN", max_length=14, blank=True, help_text="Leave blank until verified")
    email = models.EmailField(blank=True)
    orders_notification_email = models.EmailField(blank=True, help_text="Where new order/enquiry alerts go")
    phone = models.CharField(max_length=40, blank=True)
    address_line1 = models.CharField(max_length=160, blank=True)
    address_line2 = models.CharField(max_length=160, blank=True)
    suburb = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=3, choices=AU_STATES, blank=True)
    postcode = models.CharField(max_length=4, blank=True)
    trading_hours = models.TextField(blank=True, help_text="One line per day/range")
    instagram_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    tiktok_url = models.URLField(blank=True)
    tagline = models.CharField(max_length=200, blank=True)
    footer_blurb = models.TextField(blank=True)

    # Tax. Defaults are conservative; the owner must confirm with their accountant.
    gst_registered = models.BooleanField(default=False, help_text="Only enable if registered for GST")
    prices_include_gst = models.BooleanField(default=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal("0.1000"))
    tax_settings_confirmed = models.BooleanField(default=False, help_text="Owner has reviewed tax settings")

    local_pickup_enabled = models.BooleanField(default=True)
    pickup_instructions = models.TextField(blank=True)
    low_stock_alerts = models.BooleanField(default=True)
    store_open = models.BooleanField(default=True, help_text="Turn off to pause online checkout")
    checkout_notice = models.CharField(max_length=240, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Business settings"

    def __str__(self):
        return self.business_name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        cache.delete(self.CACHE_KEY)

    @classmethod
    def load(cls):
        obj = cache.get(cls.CACHE_KEY)
        if obj is None:
            obj, _ = cls.objects.get_or_create(pk=1)
            cache.set(cls.CACHE_KEY, obj, 300)
        return obj

    @property
    def address_display(self):
        parts = [self.address_line1, self.address_line2,
                 " ".join(p for p in [self.suburb, self.state, self.postcode] if p)]
        return ", ".join(p for p in parts if p)


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="audit_entries")
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    summary = models.CharField(max_length=300, blank=True)
    data = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["target_type", "target_id"])]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.action}"
