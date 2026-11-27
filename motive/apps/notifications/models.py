from django.db import models


class EmailLog(models.Model):
    """Record of each email we attempted.

    `handed_off` means the configured email backend accepted the message. It does not
    mean the recipient received it; delivery confirmation requires provider webhooks.
    """

    QUEUED, HANDED_OFF, FAILED, SKIPPED = "queued", "handed_off", "failed", "skipped"
    STATUS = [(QUEUED, "Queued"), (HANDED_OFF, "Accepted by email provider"), (FAILED, "Failed"),
              (SKIPPED, "Skipped (no recipient)")]

    template = models.CharField(max_length=60, db_index=True)
    to = models.CharField(max_length=254)
    subject = models.CharField(max_length=200)
    status = models.CharField(max_length=12, choices=STATUS, default=QUEUED, db_index=True)
    error = models.TextField(blank=True)
    related_type = models.CharField(max_length=40, blank=True)
    related_id = models.CharField(max_length=40, blank=True)
    backend = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
