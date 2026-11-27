import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import TimeStamped

MONEY = dict(max_digits=10, decimal_places=2)
ZERO = Decimal("0.00")


class Service(TimeStamped):
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=130, unique=True)
    eyebrow = models.CharField(max_length=60, blank=True)
    headline = models.CharField(max_length=200, blank=True)
    summary = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    features = models.TextField(blank=True, help_text="One bullet point per line")
    hero_image = models.ForeignKey("content.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    gallery = models.ManyToManyField("content.MediaAsset", blank=True, related_name="service_galleries")
    starting_price = models.DecimalField(**MONEY, null=True, blank=True, help_text="Optional 'from' price")
    duration = models.CharField(max_length=80, blank=True, help_text="Only if confirmed, e.g. 'Half day'")
    image_tag = models.CharField(max_length=40, blank=True)
    legacy_anchor = models.CharField(max_length=40, blank=True, help_text="Old services.html#anchor")
    is_published = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)

    class Meta:
        ordering = ["sort_order", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("storefront:service", args=[self.slug])

    def feature_list(self):
        return [ln.strip(" -•") for ln in self.features.splitlines() if ln.strip()]


class ServiceFAQ(models.Model):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="faqs")
    question = models.CharField(max_length=240)
    answer = models.TextField()
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]


class Enquiry(TimeStamped):
    """Every inbound lead: contact messages, quote requests, build requests, freight requests."""

    CONTACT, QUOTE, BUILD, PRODUCT, FREIGHT, INSTALL, WHOLESALE = (
        "contact", "quote", "build", "product", "freight", "install", "wholesale")
    KINDS = [(CONTACT, "Contact message"), (QUOTE, "Quote request"), (BUILD, "Custom build request"),
             (PRODUCT, "Product enquiry"), (FREIGHT, "Freight quote request"),
             (INSTALL, "Installation request"), (WHOLESALE, "Wholesale enquiry")]

    NEW, CONTACTED, REVIEW, PREPARED, SENT, NEGOTIATING, ACCEPTED, DECLINED, SCHEDULED, COMPLETED, CLOSED = (
        "new", "contacted", "under_review", "quote_prepared", "quote_sent", "negotiating", "accepted",
        "declined", "scheduled", "completed", "closed")
    STATUSES = [(NEW, "New enquiry"), (CONTACTED, "Contacted"), (REVIEW, "Under review"),
                (PREPARED, "Quote prepared"), (SENT, "Quote sent"), (NEGOTIATING, "Negotiating"),
                (ACCEPTED, "Accepted"), (DECLINED, "Declined"), (SCHEDULED, "Scheduled"),
                (COMPLETED, "Completed"), (CLOSED, "Closed / no action")]
    OPEN_STATUSES = [NEW, CONTACTED, REVIEW, PREPARED, SENT, NEGOTIATING]

    reference = models.CharField(max_length=16, unique=True, blank=True)
    kind = models.CharField(max_length=10, choices=KINDS, default=QUOTE, db_index=True)
    status = models.CharField(max_length=16, choices=STATUSES, default=NEW, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="enquiries")
    name = models.CharField(max_length=120)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=40, blank=True)
    preferred_contact = models.CharField(max_length=30, blank=True)
    subject = models.CharField(max_length=160, blank=True)
    vehicle_make = models.CharField(max_length=60, blank=True)
    vehicle_model = models.CharField(max_length=80, blank=True)
    vehicle_year = models.CharField(max_length=4, blank=True)
    vehicle_variant = models.CharField(max_length=80, blank=True)
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.SET_NULL)
    product = models.ForeignKey("catalog.Product", null=True, blank=True, on_delete=models.SET_NULL)
    service_label = models.CharField(max_length=120, blank=True)
    requested_modifications = models.TextField(blank=True)
    style_preferences = models.TextField(blank=True)
    budget = models.CharField(max_length=40, blank=True)
    preferred_date = models.DateField(null=True, blank=True)
    message = models.TextField(blank=True)
    source_page = models.CharField(max_length=200, blank=True)
    consent_to_contact = models.BooleanField(default=True)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="assigned_enquiries")
    scheduled_for = models.DateTimeField(null=True, blank=True)
    internal_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.reference} {self.name}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.reference:
            self.reference = f"ENQ{1000 + self.pk}"
            Enquiry.objects.filter(pk=self.pk).update(reference=self.reference)

    @property
    def vehicle_display(self):
        return " ".join(b for b in [self.vehicle_year, self.vehicle_make, self.vehicle_model, self.vehicle_variant] if b)


def private_storage():
    from django.core.files.storage import storages
    return storages["private"]


def enquiry_upload_to(instance, filename):
    return f"enquiries/{instance.enquiry_id}/{uuid.uuid4().hex}.webp"


class EnquiryAttachment(models.Model):
    VEHICLE, REFERENCE = "vehicle", "reference"
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name="attachments")
    kind = models.CharField(max_length=10, choices=[(VEHICLE, "Vehicle photo"), (REFERENCE, "Reference image")],
                            default=VEHICLE)
    file = models.ImageField(upload_to=enquiry_upload_to, storage=private_storage)
    original_filename = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Quote(TimeStamped):
    DRAFT, SENT, ACCEPTED, DECLINED, EXPIRED, CONVERTED = "draft", "sent", "accepted", "declined", "expired", "converted"
    STATUSES = [(DRAFT, "Draft"), (SENT, "Sent to customer"), (ACCEPTED, "Accepted"), (DECLINED, "Declined"),
                (EXPIRED, "Expired"), (CONVERTED, "Converted to order")]

    number = models.CharField(max_length=16, unique=True, blank=True)
    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    enquiry = models.ForeignKey(Enquiry, null=True, blank=True, on_delete=models.SET_NULL, related_name="quotes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="quotes")
    customer_name = models.CharField(max_length=120)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=40, blank=True)
    vehicle = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default=DRAFT, db_index=True)
    valid_until = models.DateField(null=True, blank=True)
    customer_notes = models.TextField(blank=True, help_text="Shown on the quote")
    internal_notes = models.TextField(blank=True)
    subtotal = models.DecimalField(**MONEY, default=ZERO)
    tax_total = models.DecimalField(**MONEY, default=ZERO)
    total = models.DecimalField(**MONEY, default=ZERO)
    deposit_amount = models.DecimalField(**MONEY, null=True, blank=True)
    deposit_payment_url = models.URLField(max_length=500, blank=True,
                                          help_text="Stripe Payment Link for the deposit (customer pays themselves)")
    sent_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    converted_order = models.ForeignKey("commerce.Order", null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="+")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.number

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = f"Q{1000 + self.pk}"
            Quote.objects.filter(pk=self.pk).update(number=self.number)

    def get_absolute_url(self):
        return reverse("storefront:quote_view", args=[self.public_token])

    def recalculate(self, business=None):
        from apps.core.models import BusinessSettings
        from apps.commerce.pricing import gst_component

        business = business or BusinessSettings.load()
        items = list(self.items.all())
        self.subtotal = sum((i.line_total for i in items), ZERO)
        self.total = self.subtotal
        self.tax_total = gst_component(self.total, business) if business.gst_registered else ZERO
        self.save(update_fields=["subtotal", "total", "tax_total", "updated_at"])


class QuoteItem(models.Model):
    SERVICE, PRODUCT, LABOUR, OTHER = "service", "product", "labour", "other"
    KINDS = [(SERVICE, "Service"), (PRODUCT, "Product / part"), (LABOUR, "Labour"), (OTHER, "Other")]
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="items")
    kind = models.CharField(max_length=10, choices=KINDS, default=SERVICE)
    description = models.CharField(max_length=240)
    product = models.ForeignKey("catalog.Product", null=True, blank=True, on_delete=models.SET_NULL)
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.SET_NULL)
    quantity = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("1"))
    unit_price = models.DecimalField(**MONEY)
    line_total = models.DecimalField(**MONEY, default=ZERO)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def save(self, *args, **kwargs):
        self.line_total = (self.quantity * self.unit_price).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)
