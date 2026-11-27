import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.core import permissions as rbac
from apps.core.csvutil import safe_cell


def test_csv_formula_injection_neutralised():
    for bad in ("=HYPERLINK(\"x\")", "+1", "-2+3", "@SUM(A1)", "\t=1"):
        assert safe_cell(bad).startswith("'")
    assert safe_cell("Normal") == "Normal"
    assert safe_cell(12) == 12


def test_rich_text_escapes_html():
    from apps.storefront.templatetags.store import rich
    out = rich('<script>alert(1)</script> **bold** <img src=x onerror=alert(1)>')
    assert "<script>" not in out and "<img" not in out
    assert "<strong>bold</strong>" in out


@pytest.mark.django_db
def test_security_headers(client, seeded):
    r = client.get("/")
    assert "default-src 'self'" in r["Content-Security-Policy"]
    assert r["X-Frame-Options"] == "DENY" or "frame-ancestors 'none'" in r["Content-Security-Policy"]
    r = client.get("/account/login/")
    assert "noindex" in r.get("X-Robots-Tag", "")


def _png_bytes(size=(40, 30)):
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 10, 10)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.django_db
def test_upload_rejects_non_images(make_user):
    from django.core.exceptions import ValidationError

    from apps.content.media import create_image_asset
    fake = SimpleUploadedFile("evil.jpg", b"<?php echo 'x'; ?>", content_type="image/jpeg")
    with pytest.raises(ValidationError):
        create_image_asset(fake)
    html = SimpleUploadedFile("x.svg", b"<svg onload=alert(1)>", content_type="image/svg+xml")
    with pytest.raises(ValidationError):
        create_image_asset(html)


@pytest.mark.django_db
def test_upload_reencodes_to_webp(make_user):
    from apps.content.media import create_image_asset
    asset = create_image_asset(SimpleUploadedFile("photo.png", _png_bytes(), content_type="image/png"),
                               alt_text="Test")
    assert asset.web_file.name.endswith(".webp") and asset.thumb_file.name.endswith(".webp")


@pytest.mark.django_db
def test_contact_honeypot_blocks_bots(client, seeded):
    from apps.services.models import Enquiry
    client.post("/contact/", {"name": "Bot", "email": "bot@example.test", "message": "spam", "website": "http://x"})
    assert not Enquiry.objects.exists()


@pytest.mark.django_db
def test_enquiry_photos_are_staff_only(client, make_user, seeded):
    from apps.services.models import Enquiry, EnquiryAttachment
    e = Enquiry.objects.create(name="A", email="a@example.test")
    att = EnquiryAttachment.objects.create(enquiry=e, file=SimpleUploadedFile("a.webp", _png_bytes()))
    url = f"/dashboard/enquiries/photo/{att.pk}/"
    assert client.get(url).status_code == 302
    client.force_login(make_user(rbac.CONTENT_EDITOR))
    assert client.get(url).status_code == 403
    client.force_login(make_user(rbac.SALES_MANAGER))
    assert client.get(url).status_code == 200
    assert client.get(url)["Cache-Control"].startswith("private")


@pytest.mark.django_db
def test_enquiry_photos_use_private_storage(settings):
    from pathlib import Path

    from apps.services.models import Enquiry, EnquiryAttachment
    e = Enquiry.objects.create(name="A", email="a@example.test")
    att = EnquiryAttachment.objects.create(enquiry=e, file=SimpleUploadedFile("a.webp", _png_bytes()))
    path = Path(att.file.path).resolve()
    assert Path(settings.MEDIA_ROOT).resolve() not in path.parents
    assert Path(settings.STORAGES["private"]["OPTIONS"]["location"]).resolve() in path.parents


@pytest.mark.django_db
def test_media_in_use_cannot_be_deleted(client, make_user, seeded):
    from apps.content.models import MediaAsset
    from apps.services.models import Service
    asset = Service.objects.exclude(hero_image=None).first().hero_image
    client.force_login(make_user(rbac.CONTENT_EDITOR))
    client.post(f"/dashboard/media/{asset.pk}/", {"action": "delete"})
    assert MediaAsset.objects.filter(pk=asset.pk).exists()


@pytest.mark.django_db
def test_seed_dev_refuses_outside_development(settings):
    from django.core.management import call_command
    from django.core.management.base import CommandError
    settings.ENVIRONMENT = "production"
    with pytest.raises(CommandError):
        call_command("seed_dev")


@pytest.mark.django_db
def test_audit_log_records_settings_change(client, make_user):
    from apps.core.models import AuditLog, BusinessSettings
    client.force_login(make_user(rbac.OWNER))
    b = BusinessSettings.load()
    data = {f.name: getattr(b, f.name) for f in BusinessSettings._meta.fields if f.name not in ("id", "updated_at")}
    data = {k: ("on" if v is True else v) for k, v in data.items() if v not in (None, False)}
    data["phone"] = "03 9000 0000"
    r = client.post("/dashboard/settings/", data)
    assert r.status_code == 302, r.content.decode()[:2000]
    assert AuditLog.objects.filter(action="settings.update").exists()
