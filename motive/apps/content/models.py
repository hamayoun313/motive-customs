from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import TimeStamped


def media_upload_to(instance, filename):
    now = timezone.now()
    return f"library/{now:%Y/%m}/{filename}"


class MediaAsset(TimeStamped):
    IMAGE, VIDEO = "image", "video"
    KIND_CHOICES = [(IMAGE, "Image"), (VIDEO, "Video link")]

    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=IMAGE)
    file = models.ImageField(upload_to=media_upload_to, blank=True, width_field="width", height_field="height")
    web_file = models.ImageField(upload_to="library/web/", blank=True, help_text="Optimised WebP copy")
    thumb_file = models.ImageField(upload_to="library/thumbs/", blank=True)
    static_path = models.CharField(max_length=255, blank=True,
                                   help_text="Bundled static image path (legacy site photos)")
    video_url = models.URLField(blank=True, help_text="YouTube, Vimeo or direct MP4 link")
    title = models.CharField(max_length=160, blank=True)
    alt_text = models.CharField(max_length=240, blank=True)
    caption = models.CharField(max_length=300, blank=True)
    credit = models.CharField(max_length=200, blank=True, help_text="Photographer / source / licence")
    folder = models.CharField(max_length=60, blank=True, db_index=True,
                              help_text="e.g. products, gallery, banners")
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    size_bytes = models.PositiveIntegerField(null=True, blank=True)
    original_filename = models.CharField(max_length=255, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title or self.original_filename or f"Media #{self.pk}"

    @property
    def url(self):
        if self.web_file:
            return self.web_file.url
        if self.file:
            return self.file.url
        if self.static_path:
            from django.templatetags.static import static
            return static(self.static_path)
        return self.video_url

    @property
    def original_url(self):
        if self.file:
            return self.file.url
        return self.url

    @property
    def thumb_url(self):
        if self.thumb_file:
            return self.thumb_file.url
        return self.url

    def references(self):
        """Every object that points at this asset. Used to block unsafe deletion."""
        refs = []
        for rel in self._meta.get_fields(include_hidden=True):
            if not rel.auto_created or rel.concrete or not rel.is_relation:
                continue
            model = rel.related_model
            if model._meta.auto_created:
                continue
            refs.extend(model._default_manager.filter(**{rel.field.name: self})[:20])
        return refs


class PublishableQuerySet(models.QuerySet):
    def published(self):
        now = timezone.now()
        return self.filter(status=Publishable.PUBLISHED).filter(
            models.Q(publish_at__isnull=True) | models.Q(publish_at__lte=now)
        )


class Publishable(models.Model):
    DRAFT, PUBLISHED = "draft", "published"
    STATUS_CHOICES = [(DRAFT, "Draft"), (PUBLISHED, "Published")]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=DRAFT, db_index=True)
    publish_at = models.DateTimeField(null=True, blank=True, help_text="Optional scheduled publish time")

    objects = PublishableQuerySet.as_manager()

    class Meta:
        abstract = True

    @property
    def is_live(self):
        return self.status == self.PUBLISHED and (self.publish_at is None or self.publish_at <= timezone.now())


class Page(TimeStamped, Publishable):
    """Editable content pages: About, policies, shipping info, warranty, etc."""

    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField(max_length=160)
    eyebrow = models.CharField(max_length=60, blank=True)
    intro = models.TextField(blank=True)
    body = models.TextField(blank=True, help_text="Blank line = new paragraph. ## Heading, - bullet, **bold**")
    hero_image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_policy = models.BooleanField(default=False)
    is_draft_policy = models.BooleanField(default=False, help_text="Shows a 'draft — pending owner approval' notice")
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)
    show_in_footer = models.BooleanField(default=False)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("storefront:page", args=[self.slug])


class HomepageSection(TimeStamped):
    HERO = "hero"
    KIND_CHOICES = [
        (HERO, "Hero banner"),
        ("stats", "Stats bar"),
        ("makes", "Shop by manufacturer"),
        ("categories", "Featured categories"),
        ("products", "Featured products"),
        ("projects", "Latest projects"),
        ("before_after", "Before & after showcase"),
        ("services", "Services"),
        ("story", "Brand story"),
        ("process", "Process steps"),
        ("trust", "Trust & service information"),
        ("news", "Latest news"),
        ("anycar", "Any make / any model"),
        ("marquee", "Scrolling marquee"),
        ("contact", "Contact & enquiry"),
        ("newsletter", "Newsletter sign-up"),
        ("testimonials", "Testimonials (verified only)"),
        ("text", "Text block"),
    ]
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    is_visible = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0, db_index=True)
    eyebrow = models.CharField(max_length=80, blank=True)
    heading = models.CharField(max_length=200, blank=True)
    subheading = models.TextField(blank=True)
    body = models.TextField(blank=True, help_text="Section text. For lists use one item per line.")
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    video_url = models.URLField(blank=True)
    primary_cta_label = models.CharField(max_length=40, blank=True)
    primary_cta_url = models.CharField(max_length=200, blank=True)
    secondary_cta_label = models.CharField(max_length=40, blank=True)
    secondary_cta_url = models.CharField(max_length=200, blank=True)
    products = models.ManyToManyField("catalog.Product", blank=True, related_name="+")
    projects = models.ManyToManyField("gallery.Project", blank=True, related_name="+")
    item_limit = models.PositiveSmallIntegerField(default=4)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.heading or '—'}"

    def body_lines(self):
        return [ln.strip() for ln in self.body.splitlines() if ln.strip()]

    def body_pairs(self):
        """Lines in 'Title | text' form become (title, text) pairs."""
        out = []
        for ln in self.body_lines():
            title, _, text = ln.partition("|")
            out.append((title.strip(), text.strip()))
        return out


class Announcement(TimeStamped):
    text = models.CharField(max_length=160)
    link = models.CharField(max_length=200, blank=True)
    link_label = models.CharField(max_length=40, blank=True, default="Shop now")
    is_active = models.BooleanField(default=False)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.text

    @classmethod
    def current(cls):
        now = timezone.now()
        return (cls.objects.filter(is_active=True)
                .filter(models.Q(starts_at__isnull=True) | models.Q(starts_at__lte=now))
                .filter(models.Q(ends_at__isnull=True) | models.Q(ends_at__gt=now))
                .first())


class FAQ(TimeStamped):
    question = models.CharField(max_length=240)
    answer = models.TextField()
    category = models.CharField(max_length=60, blank=True, default="General")
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "sort_order", "id"]
        verbose_name = "FAQ"

    def __str__(self):
        return self.question


class NavLink(models.Model):
    HEADER, FOOTER_COMPANY, FOOTER_SHOP, FOOTER_HELP = "header", "footer_company", "footer_shop", "footer_help"
    LOCATIONS = [(HEADER, "Header menu"), (FOOTER_COMPANY, "Footer: Company"), (FOOTER_SHOP, "Footer: Shop"),
                 (FOOTER_HELP, "Footer: Help")]
    location = models.CharField(max_length=20, choices=LOCATIONS, db_index=True)
    label = models.CharField(max_length=40)
    url = models.CharField(max_length=200)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    open_in_new_tab = models.BooleanField(default=False)

    class Meta:
        ordering = ["location", "sort_order", "id"]

    def __str__(self):
        return f"{self.get_location_display()}: {self.label}"


class Article(TimeStamped, Publishable):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=90, unique=True)
    excerpt = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True)
    cover = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)

    class Meta:
        ordering = ["-publish_at", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("storefront:article", args=[self.slug])


class Redirect(models.Model):
    old_path = models.CharField(max_length=255, unique=True, help_text="e.g. /shop.html")
    new_path = models.CharField(max_length=255)
    permanent = models.BooleanField(default=True)
    hits = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["old_path"]

    def __str__(self):
        return f"{self.old_path} → {self.new_path}"


class NewsletterSubscriber(TimeStamped):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    source = models.CharField(max_length=40, blank=True)
    consent_text = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return self.email


class Testimonial(TimeStamped):
    """Only real, verifiable customer feedback with the customer's permission."""

    quote = models.TextField()
    customer_name = models.CharField(max_length=80)
    vehicle = models.CharField(max_length=80, blank=True)
    source = models.CharField(max_length=120, blank=True, help_text="e.g. Google review link, permission email")
    permission_confirmed = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "-created_at"]

    def __str__(self):
        return f"{self.customer_name}: {self.quote[:40]}"
