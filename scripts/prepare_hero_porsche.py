"""Prepare transparent Porsche hero WebP from studio source (black or white BG)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageFilter
from rembg import new_session, remove

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'images' / 'source' / 'hero-porsche-original.png'
OUT_WEBP = ROOT / 'public' / 'hero-porsche.webp'
OUT_PNG = ROOT / 'public' / 'hero-porsche.png'


def main() -> None:
  src = Image.open(SRC).convert('RGBA')
  # Prefer lightweight u2net if available; rembg falls back as needed
  try:
    session = new_session('u2net')
    cut = remove(src, session=session).convert('RGBA')
  except Exception:
    cut = remove(src).convert('RGBA')

  # Soft contact shadow under the vehicle from the alpha hull
  alpha = cut.split()[-1]
  bbox = alpha.getbbox()
  out = Image.new('RGBA', cut.size, (0, 0, 0, 0))
  if bbox:
    left, top, right, bottom = bbox
    band_h = max(10, (bottom - top) // 8)
    band = alpha.crop((left, max(top, bottom - band_h * 2), right, bottom))
    band = band.resize((right - left, band_h), Image.Resampling.LANCZOS)
    band = band.filter(ImageFilter.GaussianBlur(radius=12))
    band = band.point(lambda v: int(v * 0.4))
    shadow = Image.merge('RGBA', (
      Image.new('L', cut.size, 0),
      Image.new('L', cut.size, 0),
      Image.new('L', cut.size, 0),
      Image.new('L', cut.size, 0),
    ))
    shadow_a = Image.new('L', cut.size, 0)
    y0 = bottom - band_h - 4
    shadow_a.paste(band, (left, max(0, y0)))
    shadow = Image.merge('RGBA', (
      Image.new('L', cut.size, 0),
      Image.new('L', cut.size, 0),
      Image.new('L', cut.size, 0),
      shadow_a,
    ))
    out = Image.alpha_composite(out, shadow)

  out = Image.alpha_composite(out, cut)

  OUT_WEBP.parent.mkdir(parents=True, exist_ok=True)
  out.save(OUT_PNG, 'PNG', optimize=True)
  out.save(OUT_WEBP, 'WEBP', quality=92, method=6)
  print(f'saved {OUT_WEBP} ({OUT_WEBP.stat().st_size} bytes) size={out.size} mode={out.mode}')
  print(f'alpha extrema={out.getchannel("A").getextrema()} bbox={out.getchannel("A").getbbox()}')


if __name__ == '__main__':
  main()
