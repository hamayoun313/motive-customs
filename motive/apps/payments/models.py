from django.conf import settings
from django.db import models

MONEY = dict(max_digits=10, decimal_places=2)


class Payment(models.Model):
    CREATED, PENDING, SUCCEEDED, FAILED, CANCELLED, EXPIRED = (
        "created", "pending", "succeeded", "failed", "cancelled", "expired")
    STATUS = [(CREATED, "Created"), (PENDING, "Pending"), (SUCCEEDED, "Succeeded"), (FAILED, "Failed"),
              (CANCELLED, "Cancelled"), (EXPIRED, "Expired")]

    order = models.ForeignKey("commerce.Order", on_delete=models.PROTECT, related_name="payments")
    provider = models.CharField(max_length=20, default="stripe")
    status = models.CharField(max_length=10, choices=STATUS, default=CREATED, db_index=True)
    amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=3, default="AUD")
    idempotency_key = models.CharField(max_length=80, unique=True)
    stripe_checkout_session_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, db_index=True)
    checkout_url = models.URLField(max_length=1000, blank=True)
    payment_method_type = models.CharField(max_length=40, blank=True)
    livemode = models.BooleanField(default=False)
    failure_message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.provider} {self.amount} {self.status}"


class Refund(models.Model):
    PENDING, SUCCEEDED, FAILED = "pending", "succeeded", "failed"
    STATUS = [(PENDING, "Pending"), (SUCCEEDED, "Succeeded"), (FAILED, "Failed")]

    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    order = models.ForeignKey("commerce.Order", on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(**MONEY)
    reason = models.CharField(max_length=240)
    restock = models.BooleanField(default=False)
    restock_items = models.JSONField(default=dict, blank=True, help_text="{order_item_id: qty} to restock on success")
    status = models.CharField(max_length=10, choices=STATUS, default=PENDING, db_index=True)
    stripe_refund_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    idempotency_key = models.CharField(max_length=80, unique=True)
    failure_message = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class StripeEvent(models.Model):
    """Every verified webhook event, stored once. The unique id blocks duplicate processing."""

    event_id = models.CharField(max_length=255, unique=True)
    type = models.CharField(max_length=80, db_index=True)
    livemode = models.BooleanField(default=False)
    payload = models.JSONField()
    status = models.CharField(max_length=12, default="received")
    error = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-received_at"]
