from django.conf import settings
from django.db import models


class StockMovement(models.Model):
    """Immutable ledger of every change to on-hand or reserved stock."""

    RECEIVED = "received"
    ADJUSTMENT = "adjustment"
    SALE = "sale"
    RESERVE = "reserve"
    RELEASE = "release"
    RETURN = "return"
    REASONS = [
        (RECEIVED, "Stock received"),
        (ADJUSTMENT, "Manual adjustment"),
        (SALE, "Sold (payment confirmed)"),
        (RESERVE, "Reserved at checkout"),
        (RELEASE, "Reservation released"),
        (RETURN, "Restocked after cancellation/refund"),
    ]

    variant = models.ForeignKey("catalog.ProductVariant", on_delete=models.PROTECT, related_name="movements")
    reason = models.CharField(max_length=20, choices=REASONS)
    on_hand_delta = models.IntegerField(default=0)
    reserved_delta = models.IntegerField(default=0)
    on_hand_after = models.IntegerField()
    reserved_after = models.IntegerField()
    note = models.CharField(max_length=240, blank=True)
    order = models.ForeignKey("commerce.Order", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.variant.sku} {self.reason} {self.on_hand_delta:+d}/{self.reserved_delta:+d}"


class StockReservation(models.Model):
    ACTIVE, COMMITTED, RELEASED = "active", "committed", "released"
    STATUS = [(ACTIVE, "Active"), (COMMITTED, "Committed to sale"), (RELEASED, "Released")]

    variant = models.ForeignKey("catalog.ProductVariant", on_delete=models.PROTECT, related_name="reservations")
    order = models.ForeignKey("commerce.Order", on_delete=models.CASCADE, related_name="reservations")
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=STATUS, default=ACTIVE, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["order", "variant"], name="uniq_reservation_per_line")]
