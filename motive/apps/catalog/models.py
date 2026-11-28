from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import TimeStamped

MONEY = dict(max_digits=10, decimal_places=2)


def unique_slug(model, base, instance_pk=None, field="slug", max_length=90):
    base = slugify(base)[: max_length - 6] or "item"
    slug, n = base, 2
    qs = model.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(**{field: slug}).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


class Category(TimeStamped):
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=90, unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")
    description = models.TextField(blank=True)
    image = models.ForeignKey("content.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Category, self.name, self.pk)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("storefront:category", args=[self.slug])


class Brand(TimeStamped):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    logo = models.ForeignKey("content.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Brand, self.name, self.pk)
        super().save(*args, **kwargs)


class ProductQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Product.PUBLISHED, published_at__lte=timezone.now())

    def with_listing_data(self):
        return self.select_related("category", "brand").prefetch_related("images__asset", "variants")


class Product(TimeStamped):
    DRAFT, PUBLISHED, ARCHIVED = "draft", "published", "archived"
    STATUS_CHOICES = [(DRAFT, "Draft"), (PUBLISHED, "Published"), (ARCHIVED, "Archived")]

    STANDARD = "standard"
    INSTALLED = "installed"
    MADE_TO_ORDER = "made_to_order"
    SPECIAL_ORDER = "special_order"
    QUOTE_ONLY = "quote_only"
    SERVICE = "service"
    PURCHASE_TYPES = [
        (STANDARD, "Standard — buy online, ship or collect"),
        (INSTALLED, "Supplied & installed — buy online, fitted at our workshop"),
        (MADE_TO_ORDER, "Made to order — buy online, built after purchase"),
        (SPECIAL_ORDER, "Special order — sourced after purchase"),
        (QUOTE_ONLY, "Quote only — no fixed price, enquiry instead of checkout"),
        (SERVICE, "Installation service — booked after purchase"),
    ]
    TAXABLE, GST_FREE = "taxable", "gst_free"
    TAX_CLASSES = [(TAXABLE, "Taxable (GST applies)"), (GST_FREE, "GST-free")]

    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    sku = models.CharField("SKU", max_length=64, unique=True)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")

    price = models.DecimalField(**MONEY, null=True, blank=True, validators=[MinValueValidator(Decimal("0"))],
                                help_text="Regular price in AUD. Leave blank for quote-only products.")
    sale_price = models.DecimalField(**MONEY, null=True, blank=True, validators=[MinValueValidator(Decimal("0"))])
    cost_price = models.DecimalField(**MONEY, null=True, blank=True, validators=[MinValueValidator(Decimal("0"))],
                                     help_text="Internal only. Never shown to customers.")
    tax_class = models.CharField(max_length=10, choices=TAX_CLASSES, default=TAXABLE)

    purchase_type = models.CharField(max_length=20, choices=PURCHASE_TYPES, default=STANDARD)
    lead_time = models.CharField(max_length=120, blank=True, help_text="e.g. 'Ships in 3–4 weeks' (only if confirmed)")
    track_inventory = models.BooleanField(default=True)
    fits_any_vehicle = models.BooleanField(default=False,
                                           help_text="Supplied to suit any make/model (fitted to order)")

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=DRAFT, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    badge = models.CharField(max_length=30, blank=True, help_text="Short label, e.g. New Arrival")

    material = models.CharField(max_length=80, blank=True)
    colour = models.CharField(max_length=80, blank=True)
    finish = models.CharField(max_length=80, blank=True)
    weight_kg = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    length_cm = models.DecimalField(max_digits=7, decimal_places=1, null=True, blank=True)
    width_cm = models.DecimalField(max_digits=7, decimal_places=1, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=7, decimal_places=1, null=True, blank=True)
    is_oversized = models.BooleanField(default=False, help_text="Needs freight — manual freight quote")

    warranty_info = models.TextField(blank=True)
    installation_info = models.TextField(blank=True)
    shipping_info = models.TextField(blank=True)

    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)
    related_products = models.ManyToManyField("self", blank=True, symmetrical=False)
    legacy_id = models.CharField(max_length=120, blank=True, db_index=True)

    search_text = models.TextField(blank=True, editable=False)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-is_featured", "name"]
        indexes = [
            models.Index(fields=["status", "published_at"]),
            models.Index(fields=["category", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(sale_price__isnull=True) | Q(price__isnull=False),
                name="sale_requires_regular_price",
            ),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Product, self.name, self.pk, max_length=200)
        if self.status == self.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        self.search_text = " ".join(filter(None, [
            self.name, self.sku, self.short_description, self.material, self.colour, self.finish,
            self.category.name if self.category_id else "", self.brand.name if self.brand_id else "",
        ])).lower()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("storefront:product", args=[self.slug])

    # ---- pricing ----
    @property
    def on_sale(self):
        return self.price is not None and self.sale_price is not None and self.sale_price < self.price

    @property
    def current_price(self):
        if self.price is None:
            return None
        return self.sale_price if self.on_sale else self.price

    @property
    def is_purchasable_online(self):
        return self.status == self.PUBLISHED and self.purchase_type != self.QUOTE_ONLY and self.price is not None

    @property
    def is_live(self):
        return self.status == self.PUBLISHED and self.published_at is not None and self.published_at <= timezone.now()

    # ---- media ----
    @property
    def primary_image(self):
        imgs = list(self.images.all())
        return imgs[0] if imgs else None

    # ---- variants / stock ----
    @property
    def default_variant(self):
        variants = [v for v in self.variants.all() if v.is_active]
        for v in variants:
            if v.is_default:
                return v
        return variants[0] if variants else None

    @property
    def active_variants(self):
        return [v for v in self.variants.all() if v.is_active]

    @property
    def has_options(self):
        return len(self.active_variants) > 1

    @property
    def total_available(self):
        return sum(v.available for v in self.active_variants)

    @property
    def availability(self):
        """One of: in_stock, low_stock, backorder, made_to_order, out_of_stock, enquire."""
        if self.purchase_type == self.QUOTE_ONLY or self.price is None:
            return "enquire"
        if self.purchase_type in (self.MADE_TO_ORDER, self.SPECIAL_ORDER):
            return "made_to_order"
        if not self.track_inventory:
            return "in_stock"
        variants = self.active_variants
        if any(v.available > 0 for v in variants):
            if all(v.available <= v.low_stock_threshold for v in variants if v.available > 0):
                return "low_stock"
            return "in_stock"
        if any(v.allow_backorder for v in variants):
            return "backorder"
        return "out_of_stock"

    # ---- fitment ----
    @property
    def has_verified_fitment(self):
        return any(f.status == Fitment.VERIFIED for f in self.fitments.all())

    @property
    def requires_fitment_confirmation(self):
        return not self.fits_any_vehicle and not self.has_verified_fitment


class ProductVariant(TimeStamped):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField("SKU", max_length=64, unique=True)
    name = models.CharField(max_length=120, blank=True, help_text="Option label, e.g. '2019–2021 · Black'")
    price = models.DecimalField(**MONEY, null=True, blank=True, help_text="Blank = product price")
    sale_price = models.DecimalField(**MONEY, null=True, blank=True)
    stock_on_hand = models.IntegerField(default=0)
    stock_reserved = models.IntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=2)
    allow_backorder = models.BooleanField(default=False)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    weight_kg = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(stock_on_hand__gte=0), name="stock_on_hand_non_negative"),
            models.CheckConstraint(condition=Q(stock_reserved__gte=0), name="stock_reserved_non_negative"),
        ]

    def __str__(self):
        return f"{self.product.name}{' — ' + self.name if self.name else ''}"

    @property
    def available(self):
        return max(self.stock_on_hand - self.stock_reserved, 0)

    @property
    def unit_price(self):
        """Server-side source of truth for what this variant costs right now."""
        base = self.price if self.price is not None else self.product.price
        if base is None:
            return None
        sale = self.sale_price if self.sale_price is not None else (
            self.product.sale_price if self.price is None else None)
        if sale is not None and sale < base:
            return sale
        return base

    @property
    def regular_price(self):
        return self.price if self.price is not None else self.product.price

    @property
    def effective_weight(self):
        return self.weight_kg if self.weight_kg is not None else self.product.weight_kg

    @property
    def is_low_stock(self):
        return self.product.track_inventory and self.available <= self.low_stock_threshold

    def can_fulfil(self, qty):
        if not self.product.track_inventory or self.product.purchase_type in (
                Product.MADE_TO_ORDER, Product.SPECIAL_ORDER):
            return True
        return self.available >= qty or self.allow_backorder


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    asset = models.ForeignKey("content.MediaAsset", on_delete=models.PROTECT, related_name="product_images")
    variant = models.ForeignKey(ProductVariant, null=True, blank=True, on_delete=models.SET_NULL)
    sort_order = models.PositiveIntegerField(default=0)
    fit = models.CharField(max_length=10, choices=[("cover", "Fill frame"), ("contain", "Show whole image")],
                           default="cover")
    position = models.CharField(max_length=30, blank=True, help_text="CSS object-position, e.g. 'center 45%'")

    class Meta:
        ordering = ["sort_order", "id"]

    @property
    def url(self):
        return self.asset.url

    @property
    def alt(self):
        return self.asset.alt_text or self.product.name


class ProductVideo(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="videos")
    url = models.URLField()
    title = models.CharField(max_length=120, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    @property
    def embed_url(self):
        from apps.core.video import embed_url
        return embed_url(self.url)


class ProductSpec(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="specs")
    label = models.CharField(max_length=80)
    value = models.CharField(max_length=240)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]


class FitmentQuerySet(models.QuerySet):
    def matching(self, make=None, model=None, generation=None, year=None):
        qs = self
        if make:
            qs = qs.filter(make=make)
        if model:
            qs = qs.filter(Q(model__isnull=True) | Q(model=model))
        if generation:
            qs = qs.filter(Q(generation__isnull=True) | Q(generation=generation))
        if year:
            qs = qs.filter(Q(year_from__isnull=True) | Q(year_from__lte=year))
            qs = qs.filter(Q(year_to__isnull=True) | Q(year_to__gte=year))
            qs = qs.filter(Q(generation__isnull=True) | (
                Q(generation__year_start__lte=year) & (Q(generation__year_end__isnull=True) | Q(generation__year_end__gte=year))
            ))
        return qs


class Fitment(TimeStamped):
    VERIFIED, UNCONFIRMED = "verified", "unconfirmed"
    STATUS_CHOICES = [(VERIFIED, "Verified by Motive Customs"),
                      (UNCONFIRMED, "Listed — confirmation required before purchase")]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="fitments")
    make = models.ForeignKey("vehicles.Make", on_delete=models.PROTECT)
    model = models.ForeignKey("vehicles.VehicleModel", null=True, blank=True, on_delete=models.PROTECT,
                              help_text="Blank = every model of this make")
    generation = models.ForeignKey("vehicles.Generation", null=True, blank=True, on_delete=models.PROTECT)
    year_from = models.PositiveSmallIntegerField(null=True, blank=True)
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.CharField(max_length=240, blank=True, help_text="e.g. 'AMG Line bumper only'")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=UNCONFIRMED)
    verified_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    objects = FitmentQuerySet.as_manager()

    class Meta:
        ordering = ["make__name", "model__name", "year_from"]
        indexes = [models.Index(fields=["make", "model", "generation"])]

    def __str__(self):
        bits = [self.model and str(self.model) or self.make.name]
        if self.generation:
            bits.append(self.generation.name)
        if self.year_from or self.year_to:
            bits.append(f"{self.year_from or '…'}–{self.year_to or 'on'}")
        return " ".join(bits)


class ProductReview(TimeStamped):
    """A customer review. Hidden until a staff member publishes it. Never seeded with fake quotes."""
    PENDING, PUBLISHED, REJECTED = "pending", "published", "rejected"
    STATUSES = [(PENDING, "Pending review"), (PUBLISHED, "Published"), (REJECTED, "Rejected")]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=120)
    body = models.TextField(max_length=2000)
    verified_purchase = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUSES, default=PENDING, db_index=True)
    moderated_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+")
    moderated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["product", "user"], name="uniq_review_per_customer")]

    def __str__(self):
        return f"{self.rating}/5 {self.product} by {self.user}"
