"""Helpers shared by the content/catalogue import commands."""
from apps.content.models import MediaAsset

LEGACY_CREDIT = "Image carried over from the previous website. Source and licence to be confirmed by the owner."


def static_asset(path, alt="", title=""):
    """Get or create a MediaAsset that points at a file shipped in /static (no upload)."""
    asset, created = MediaAsset.objects.get_or_create(
        static_path=path, defaults={"alt_text": alt[:240], "title": title[:160], "folder": "legacy",
                                    "credit": LEGACY_CREDIT})
    if not created and alt and not asset.alt_text:
        asset.alt_text = alt[:240]
        asset.save(update_fields=["alt_text", "updated_at"])
    return asset
