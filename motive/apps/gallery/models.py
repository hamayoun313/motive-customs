from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import TimeStamped


class Project(TimeStamped):
    DRAFT, PUBLISHED = "draft", "published"

    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=170, unique=True)
    vehicle_name = models.CharField(max_length=120, help_text="e.g. 2023 Ford Ranger Raptor")
    make = models.ForeignKey("vehicles.Make", null=True, blank=True, on_delete=models.SET_NULL)
    model = models.ForeignKey("vehicles.VehicleModel", null=True, blank=True, on_delete=models.SET_NULL)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    summary = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    cover = models.ForeignKey("content.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    video_url = models.URLField(blank=True)
    products = models.ManyToManyField("catalog.Product", blank=True, related_name="projects")
    services = models.ManyToManyField("services.Service", blank=True, related_name="projects")
    completed_on = models.DateField(null=True, blank=True)
    is_featured = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=[(DRAFT, "Draft"), (PUBLISHED, "Published")], default=DRAFT,
                              db_index=True)
    is_sample = models.BooleanField(default=False,
                                    help_text="Demonstration content — labelled publicly as a sample, not a customer build")
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)

    class Meta:
        ordering = ["-is_featured", "-completed_on", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:160]
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("storefront:project", args=[self.slug])

    def images_of(self, kind):
        return [i for i in self.images.all() if i.kind == kind]

    @property
    def before_images(self):
        return self.images_of(ProjectImage.BEFORE)

    @property
    def after_images(self):
        return self.images_of(ProjectImage.AFTER)

    @property
    def gallery_images(self):
        return self.images_of(ProjectImage.GALLERY)

    @property
    def cover_url(self):
        if self.cover:
            return self.cover.url
        imgs = self.after_images or self.gallery_images or self.before_images
        return imgs[0].asset.url if imgs else ""

    @property
    def embed_url(self):
        from apps.core.video import embed_url
        return embed_url(self.video_url)


class ProjectImage(models.Model):
    BEFORE, AFTER, GALLERY = "before", "after", "gallery"
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    asset = models.ForeignKey("content.MediaAsset", on_delete=models.PROTECT, related_name="project_images")
    kind = models.CharField(max_length=10, choices=[(BEFORE, "Before"), (AFTER, "After"), (GALLERY, "Gallery")],
                            default=GALLERY)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["kind", "sort_order", "id"]
