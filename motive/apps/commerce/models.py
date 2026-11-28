import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from apps.core.models import AU_STATES, TimeStamped

MONEY = dict(max_digits=10, decimal_places=2)
ZERO = Decimal("0.00")


# ---------------------------------------------------------------- Discounts
class Discount(TimeStamped):
    PERCENT, FIXED, FREE_SHIPPING = "percent", "fixed", "free_shipping"
    KINDS = [(PERCENT, "Percentage off"), (FIXED, "Fixed amount off"), (FREE_SHIPPING, "Free shipping")]
    SCOPE_ORDER, SCOPE_PRODUCTS, SCOPE_CATEGORIES = "order", "products", "categories"
    SCOPES = [(SCOPE_ORDER, "Whole order"), (SCOPE_PRODUCTS, "Specific products"),
              (SCOPE_CATEGORIES, "Specific categories")]
    ELIG_ALL, ELIG_REGISTERED, ELIG_FIRST_ORDER, ELIG_LIST = "all", "registered", "first_order", "list"
    ELIGIBILITY = [(ELIG_ALL, "Everyone"), (ELIG_REGISTERED, "Registered customers only"),
                   (ELIG_FIRST_ORDER, "First order only"), (ELIG_LIST, "Specific email addresses")]

    code = models.CharField(max_length=40, unique=True, help_text="Customers type this at checkout")
    name = models.CharField(max_length=120, help_text="Internal name")
    kind = models.CharField(max_length=15, choices=KINDS, default=PERCENT)
    value = models.DecimalField(**MONEY, default=ZERO, validators=[MinValueValidator(ZERO)],
                                help_text="Percent (e.g. 10) or dollar amount")
    scope = models.CharField(max_length=12, choices=SCOPES, default=SCOPE_ORDER)
    products = models.ManyToManyField("catalog.Product", blank=True)
    categories = models.ManyToManyField("catalog.Category", blank=True)
    exclude_sale_items = models.BooleanField(default=True)
    min_subtotal = models.DecimalField(**MONEY, null=True, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True, help_text="Total uses allowed")
    per_customer_limit = models.PositiveIntegerField(null=True, blank=True, default=1)
    times_used = models.PositiveIntegerField(default=0)
    eligibility = models.CharField(max_length=12, choices=ELIGIBILITY, default=ELIG_ALL)
    eligible_emails = models.TextField(blank=True, help_text="One email per line (for 'specific emails')")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=~Q(kind="percent") | Q(value__lte=100), name="percent_max_100"),
        ]

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    @property
    def is_current(self):
        now = timezone.now()
        return (self.is_active and (self.starts_at is None or self.starts_at <= now)
                and (self.ends_at is None or self.ends_at > now))


class DiscountRedemption(models.Model):
    discount = models.ForeignKey(Discount, on_delete=models.PROTECT, related_name="redemptions")
    order = models.OneToOneField("commerce.Order", on_delete=models.CASCADE, related_name="redemption")
    email = models.EmailField(db_index=True)
    amount = models.DecimalField(**MONEY)
    created_at = models.DateTimeField(auto_now_add=True)


# ---------------------------------------------------------------- Shipping
class ShippingZone(models.Model):
    name = models.CharField(max_length=80)
    states = models.CharField(max_length=60, blank=True, help_text="Comma separated, e.g. VIC,NSW. Blank = all")
    postcode_ranges = models.CharField(max_length=300, blank=True,
                                       help_text="Optional, e.g. 3000-3207,3800. Narrows the zone.")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.name

    def matches(self, state, postcode):
        states = [s.strip().upper() for s in self.states.split(",") if s.strip()]
        if states and (state or "").upper() not in states:
            return False
        ranges = [r.strip() for r in self.postcode_ranges.split(",") if r.strip()]
        if not ranges:
            return True
        try:
            pc = int(postcode)
        except (TypeError, ValueError):
            return False
        for r in ranges:
            lo, _, hi = r.partition("-")
            try:
                if int(lo) <= pc <= int(hi or lo):
                    return True
            except ValueError:
                continue
        return False


class ShippingMethod(models.Model):
    STANDARD, EXPRESS, PICKUP, INSTALL, FREIGHT = "standard", "express", "pickup", "install", "freight"
    KINDS = [(STANDARD, "Standard delivery"), (EXPRESS, "Express delivery"), (PICKUP, "Local pickup"),
             (INSTALL, "Fitted at our workshop"), (FREIGHT, "Freight — quoted manually")]

    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=KINDS, default=STANDARD)
    zone = models.ForeignKey(ShippingZone, null=True, blank=True, on_delete=models.CASCADE,
                             help_text="Blank = available everywhere")
    description = models.CharField(max_length=200, blank=True)
    estimated_days = models.CharField(max_length=60, blank=True, help_text="Only if confirmed, e.g. '3–7 business days'")
    base_rate = models.DecimalField(**MONEY, default=ZERO)
    per_kg_rate = models.DecimalField(**MONEY, default=ZERO, help_text="Added per kg of order weight")
    free_over = models.DecimalField(**MONEY, null=True, blank=True, help_text="Free when subtotal ≥ this amount")
    min_subtotal = models.DecimalField(**MONEY, null=True, blank=True)
    max_subtotal = models.DecimalField(**MONEY, null=True, blank=True)
    max_weight_kg = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    allows_oversized = models.BooleanField(default=False)
    taxable = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.name

    @property
    def needs_address(self):
        return self.kind in (self.STANDARD, self.EXPRESS, self.FREIGHT)


# ---------------------------------------------------------------- Cart
class Cart(TimeStamped):
    OPEN, CONVERTED, MERGED = "open", "converted", "merged"
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                             related_name="carts")
    status = models.CharField(max_length=10, default=OPEN, db_index=True)
    discount = models.ForeignKey(Discount, null=True, blank=True, on_delete=models.SET_NULL)
    recovery_sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Cart {self.token}"


class CartItem(TimeStamped):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey("catalog.ProductVariant", on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    vehicle_note = models.CharField(max_length=160, blank=True, help_text="Customer's vehicle for fitment check")

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [models.UniqueConstraint(fields=["cart", "variant"], name="uniq_cart_variant")]


# ---------------------------------------------------------------- Orders
class Order(TimeStamped):
    # Fulfilment / order lifecycle
    PENDING_PAYMENT = "pending_payment"
    PAYMENT_CONFIRMED = "payment_confirmed"
    PROCESSING = "processing"
    AWAITING_STOCK = "awaiting_stock"
    READY_FOR_PICKUP = "ready_for_pickup"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"
    STATUS_CHOICES = [
        (PENDING_PAYMENT, "Pending payment"), (PAYMENT_CONFIRMED, "Payment confirmed"),
        (PROCESSING, "Processing"), (AWAITING_STOCK, "Awaiting stock"), (READY_FOR_PICKUP, "Ready for pickup"),
        (SHIPPED, "Shipped"), (DELIVERED, "Delivered"), (COMPLETED, "Completed / fitted"),
        (CANCELLED, "Cancelled"), (REFUNDED, "Refunded"), (PARTIALLY_REFUNDED, "Partially refunded"),
    ]
    STAFF_SETTABLE = [PROCESSING, AWAITING_STOCK, READY_FOR_PICKUP, SHIPPED, DELIVERED, COMPLETED, CANCELLED]

    # Payment status kept separately from fulfilment.
    PAY_UNPAID, PAY_PENDING, PAY_PAID, PAY_FAILED, PAY_EXPIRED = "unpaid", "pending", "paid", "failed", "expired"
    PAY_REFUNDED, PAY_PARTIAL = "refunded", "partially_refunded"
    PAYMENT_STATUS_CHOICES = [
        (PAY_UNPAID, "Unpaid"), (PAY_PENDING, "Processing"), (PAY_PAID, "Paid"), (PAY_FAILED, "Failed"),
        (PAY_EXPIRED, "Expired / abandoned"), (PAY_REFUNDED, "Refunded"), (PAY_PARTIAL, "Partially refunded"),
    ]

    SHIP, PICKUP, INSTALL = "ship", "pickup", "install"
    FULFILMENT_CHOICES = [(SHIP, "Delivery"), (PICKUP, "Local pickup"), (INSTALL, "Fitted at workshop")]

    number = models.CharField(max_length=20, unique=True, blank=True)
    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    checkout_key = models.CharField(max_length=80, unique=True, help_text="Prevents duplicate orders")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="orders")
    cart = models.ForeignKey(Cart, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING_PAYMENT, db_index=True)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default=PAY_UNPAID,
                                      db_index=True)

    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=40, blank=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    marketing_consent = models.BooleanField(default=False)

    billing_line1 = models.CharField(max_length=160, blank=True)
    billing_line2 = models.CharField(max_length=160, blank=True)
    billing_suburb = models.CharField(max_length=80, blank=True)
    billing_state = models.CharField(max_length=3, choices=AU_STATES, blank=True)
    billing_postcode = models.CharField(max_length=4, blank=True)

    fulfilment_method = models.CharField(max_length=10, choices=FULFILMENT_CHOICES, default=SHIP)
    shipping_name = models.CharField(max_length=160, blank=True)
    shipping_company = models.CharField(max_length=120, blank=True)
    shipping_line1 = models.CharField(max_length=160, blank=True)
    shipping_line2 = models.CharField(max_length=160, blank=True)
    shipping_suburb = models.CharField(max_length=80, blank=True)
    shipping_state = models.CharField(max_length=3, choices=AU_STATES, blank=True)
    shipping_postcode = models.CharField(max_length=4, blank=True)
    shipping_method = models.ForeignKey(ShippingMethod, null=True, blank=True, on_delete=models.SET_NULL)
    shipping_method_name = models.CharField(max_length=80, blank=True)

    currency = models.CharField(max_length=3, default="AUD")
    subtotal = models.DecimalField(**MONEY, default=ZERO)
    discount_total = models.DecimalField(**MONEY, default=ZERO)
    shipping_total = models.DecimalField(**MONEY, default=ZERO)
    tax_total = models.DecimalField(**MONEY, default=ZERO, help_text="GST included in total")
    total = models.DecimalField(**MONEY, default=ZERO)
    refunded_total = models.DecimalField(**MONEY, default=ZERO)
    discount_code = models.CharField(max_length=40, blank=True)
    discount = models.ForeignKey(Discount, null=True, blank=True, on_delete=models.SET_NULL)
    gst_registered = models.BooleanField(default=False)
    prices_include_gst = models.BooleanField(default=True)

    customer_note = models.TextField(blank=True)
    vehicle_details = models.CharField(max_length=200, blank=True)
    installation_request = models.TextField(blank=True)
    preferred_install_date = models.DateField(null=True, blank=True)

    placed_at = models.DateTimeField(default=timezone.now, db_index=True)
    paid_at = models.DateTimeField(null=True, blank=True, db_index=True)
    reservation_expires_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-placed_at"]
        indexes = [models.Index(fields=["payment_status", "status"])]
        constraints = [
            models.CheckConstraint(condition=Q(total__gte=0), name="order_total_non_negative"),
            models.CheckConstraint(condition=Q(refunded_total__lte=models.F("total")), name="refund_lte_total"),
        ]

    def __str__(self):
        return self.number or f"Order #{self.pk}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = f"MC{10000 + self.pk}"
            Order.objects.filter(pk=self.pk).update(number=self.number)

    def get_absolute_url(self):
        return reverse("storefront:order_status", args=[self.public_token])

    @property
    def customer_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_paid(self):
        return self.payment_status in (self.PAY_PAID, self.PAY_PARTIAL, self.PAY_REFUNDED)

    @property
    def refundable_amount(self):
        return max(self.total - self.refunded_total, ZERO)

    @property
    def net_total(self):
        return self.total - self.refunded_total

    @property
    def shipping_address_lines(self):
        if self.fulfilment_method != self.SHIP:
            return []
        return [l for l in [self.shipping_name, self.shipping_company, self.shipping_line1, self.shipping_line2,
                            f"{self.shipping_suburb} {self.shipping_state} {self.shipping_postcode}".strip()] if l]

    @property
    def billing_address_lines(self):
        return [l for l in [self.billing_line1, self.billing_line2,
                            f"{self.billing_suburb} {self.billing_state} {self.billing_postcode}".strip()] if l]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", null=True, blank=True, on_delete=models.SET_NULL)
    variant = models.ForeignKey("catalog.ProductVariant", null=True, blank=True, on_delete=models.SET_NULL)
    # Snapshots so history survives later product edits or archiving.
    product_name = models.CharField(max_length=180)
    variant_name = models.CharField(max_length=120, blank=True)
    sku = models.CharField(max_length=64)
    description = models.CharField(max_length=300, blank=True)
    image_url = models.CharField(max_length=300, blank=True)
    purchase_type = models.CharField(max_length=20)
    tax_class = models.CharField(max_length=10)
    unit_price = models.DecimalField(**MONEY)
    quantity = models.PositiveIntegerField()
    line_subtotal = models.DecimalField(**MONEY)
    discount_amount = models.DecimalField(**MONEY, default=ZERO)
    line_total = models.DecimalField(**MONEY)
    tax_amount = models.DecimalField(**MONEY, default=ZERO)
    vehicle_note = models.CharField(max_length=160, blank=True)
    fitment_confirmation_required = models.BooleanField(default=False)
    quantity_deducted = models.PositiveIntegerField(default=0, help_text="Units taken from stock at payment")
    quantity_restocked = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.quantity} × {self.product_name}"


class OrderEvent(models.Model):
    STATUS, PAYMENT, NOTE, EMAIL, SYSTEM = "status", "payment", "note", "email", "system"
    KINDS = [(STATUS, "Status change"), (PAYMENT, "Payment"), (NOTE, "Internal note"), (EMAIL, "Email"),
             (SYSTEM, "System")]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=10, choices=KINDS)
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20, blank=True)
    message = models.TextField(blank=True)
    customer_visible = models.BooleanField(default=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class Shipment(TimeStamped):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="shipments")
    carrier = models.CharField(max_length=60)
    tracking_number = models.CharField(max_length=80, blank=True)
    tracking_url = models.URLField(blank=True)
    shipped_at = models.DateTimeField(default=timezone.now)
    delivered_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ["-shipped_at"]
