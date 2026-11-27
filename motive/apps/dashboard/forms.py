from django import forms
from django.core.exceptions import ValidationError

from apps.content.media import create_image_asset
from apps.content.models import MediaAsset


class StyledMixin:
    """Consistent widgets for dashboard forms."""

    def style(self):
        for name, f in self.fields.items():
            w = f.widget
            if isinstance(w, forms.CheckboxSelectMultiple):
                continue
            if isinstance(w, forms.Textarea):
                w.attrs.setdefault("rows", 4 if name not in ("body", "description") else 10)
            if isinstance(w, (forms.DateTimeInput,)):
                w.input_type = "datetime-local"
                w.format = "%Y-%m-%dT%H:%M"
            if isinstance(w, forms.DateInput):
                w.input_type = "date"
                w.format = "%Y-%m-%d"


class MediaUploadMixin:
    """For every ForeignKey to MediaAsset, add an optional '<field>_upload' image field.

    Uploading a file creates a validated, re-encoded MediaAsset and assigns it, so editors never need to
    visit the media library first.
    """

    media_folder = ""

    def add_media_uploads(self):
        self._media_fields = []
        for name, f in list(self.fields.items()):
            if isinstance(f, forms.ModelChoiceField) and f.queryset.model is MediaAsset:
                f.queryset = MediaAsset.objects.filter(kind=MediaAsset.IMAGE).order_by("-created_at")
                f.label_from_instance = lambda a: a.title or a.original_filename or f"Image #{a.pk}"
                f.help_text = "Pick from the media library, or upload a new image below."
                self.fields[f"{name}_upload"] = forms.ImageField(
                    required=False, label=f"Upload new {f.label.lower()}",
                    widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}))
                self.fields[f"{name}_alt"] = forms.CharField(
                    required=False, max_length=200, label="Alt text for new image",
                    help_text="Describe the image for screen readers and search engines.")
                self._media_fields.append(name)

    def save_media_uploads(self, instance, user):
        for name in getattr(self, "_media_fields", []):
            upload = self.cleaned_data.get(f"{name}_upload")
            if upload:
                try:
                    asset = create_image_asset(upload, user=user, folder=self.media_folder,
                                               alt_text=self.cleaned_data.get(f"{name}_alt", ""))
                except ValidationError as e:
                    raise ValidationError({f"{name}_upload": e.messages})
                setattr(instance, name, asset)


def build_form_class(model, fields=None, exclude=None, widgets=None, base=forms.ModelForm, labels=None,
                     help_texts=None, folder=""):
    meta_attrs = {"model": model, "widgets": widgets or {}, "labels": labels or {}, "help_texts": help_texts or {}}
    if fields:
        meta_attrs["fields"] = fields
    else:
        meta_attrs["exclude"] = exclude or []
    Meta = type("Meta", (), meta_attrs)

    def __init__(self, *args, **kwargs):
        base.__init__(self, *args, **kwargs)
        self.style()
        self.add_media_uploads()

    return type(f"{model.__name__}DashboardForm", (StyledMixin, MediaUploadMixin, base),
                {"Meta": Meta, "__init__": __init__, "media_folder": folder})
