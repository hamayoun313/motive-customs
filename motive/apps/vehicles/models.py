from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify


class Make(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)
    logo = models.ForeignKey("content.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False, help_text="Show in 'Shop by manufacturer'")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class VehicleModel(models.Model):
    make = models.ForeignKey(Make, on_delete=models.CASCADE, related_name="models")
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=90)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["make__name", "name"]
        constraints = [models.UniqueConstraint(fields=["make", "slug"], name="uniq_model_per_make")]

    def __str__(self):
        return f"{self.make.name} {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


BODY_TYPES = [
    ("", "Any"), ("sedan", "Sedan"), ("coupe", "Coupe"), ("convertible", "Convertible"), ("wagon", "Wagon"),
    ("hatch", "Hatchback"), ("suv", "SUV"), ("ute", "Ute / Pickup"), ("van", "Van"),
]


class Generation(models.Model):
    """A generation/series of a model, e.g. Mercedes-Benz C-Class W205 (2015-2021)."""

    model = models.ForeignKey(VehicleModel, on_delete=models.CASCADE, related_name="generations")
    name = models.CharField(max_length=80, help_text="e.g. W205, Mk8, Next-Gen")
    chassis_code = models.CharField(max_length=40, blank=True)
    series = models.CharField(max_length=60, blank=True, help_text="e.g. Pre-facelift, Facelift")
    body_type = models.CharField(max_length=20, choices=BODY_TYPES, blank=True)
    trim = models.CharField(max_length=80, blank=True, help_text="e.g. AMG Line, Wildtrak")
    engine = models.CharField(max_length=80, blank=True)
    year_start = models.PositiveSmallIntegerField()
    year_end = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Blank = current")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["model__make__name", "model__name", "year_start", "name"]

    def __str__(self):
        bits = [str(self.model), self.name, self.series, self.body_type and self.get_body_type_display(), self.trim]
        return " ".join(b for b in bits if b) + f" ({self.years_display})"

    @property
    def years_display(self):
        return f"{self.year_start}–{self.year_end or 'on'}"

    def covers_year(self, year):
        return self.year_start <= year <= (self.year_end or 9999)

    def clean(self):
        if self.year_end and self.year_end < self.year_start:
            raise ValidationError({"year_end": "End year must be after start year."})
