"""Upload validation and web optimisation for images.

Files are opened with Pillow and fully decoded; anything that isn't a real
JPEG/PNG/WebP/GIF image is rejected regardless of its name or declared type.
Originals are kept; a resized WebP copy and a thumbnail are generated for delivery.
"""
import io
import os
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif"}
MAX_PIXELS = 60_000_000
WEB_MAX = 2000
THUMB_MAX = 480

Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def validate_image(upload):
    size = getattr(upload, "size", None) or 0
    if size > settings.MAX_IMAGE_UPLOAD_BYTES:
        raise ValidationError(f"Image is too large (max {settings.MAX_IMAGE_UPLOAD_BYTES // (1024 * 1024)} MB).")
    try:
        upload.seek(0)
        img = Image.open(upload)
        fmt = img.format
        img.verify()
        upload.seek(0)
        img = Image.open(upload)
        img.load()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValidationError("That file isn't a valid image. Use JPG, PNG, WebP or GIF.")
    finally:
        upload.seek(0)
    if fmt not in ALLOWED_FORMATS:
        raise ValidationError("Unsupported image type. Use JPG, PNG, WebP or GIF.")
    if img.width * img.height > MAX_PIXELS:
        raise ValidationError("Image dimensions are too large.")
    return fmt, img


def _to_webp(img, max_side, quality=82):
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
    img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=quality, method=5)
    return ContentFile(buf.getvalue())


def safe_name(original, ext):
    stem = os.path.splitext(os.path.basename(original or "image"))[0][:40]
    stem = "".join(c if c.isalnum() or c in "-_" else "-" for c in stem).strip("-") or "image"
    return f"{stem}-{uuid.uuid4().hex[:8]}.{ext}"


def create_image_asset(upload, *, user=None, folder="", alt_text="", title=""):
    from .models import MediaAsset

    fmt, img = validate_image(upload)
    ext = ALLOWED_FORMATS[fmt]
    asset = MediaAsset(kind=MediaAsset.IMAGE, folder=folder, alt_text=alt_text[:240],
                       title=title or os.path.splitext(os.path.basename(upload.name))[0][:160],
                       original_filename=os.path.basename(upload.name)[:255], size_bytes=upload.size,
                       uploaded_by=user)
    # Re-encode the original to strip any trailing payloads and EXIF location data.
    clean = io.BytesIO()
    save_img = ImageOps.exif_transpose(img)
    if fmt == "JPEG":
        save_img.convert("RGB").save(clean, "JPEG", quality=92)
    else:
        save_img.save(clean, fmt)
    asset.file.save(safe_name(upload.name, ext), ContentFile(clean.getvalue()), save=False)
    asset.web_file.save(safe_name(upload.name, "webp"), _to_webp(img, WEB_MAX), save=False)
    asset.thumb_file.save(safe_name(upload.name, "webp"), _to_webp(img, THUMB_MAX, 75), save=False)
    asset.save()
    return asset


def sanitise_attachment(upload):
    """For customer-submitted photos: validate then store only a re-encoded WebP."""
    _, img = validate_image(upload)
    return _to_webp(img, WEB_MAX)
