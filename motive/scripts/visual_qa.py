"""Automated responsive layout checks + screenshots against a running dev server.

Usage (dev only):
    uv run --with playwright python scripts/visual_qa.py [--base http://localhost:8001] [--shots]

Uses the locally installed Google Chrome. Signs in as the dev owner (owner@motive.test) through the
real login + TOTP flow so dashboard screens are checked too. Writes qa/report.json and, with --shots,
full-page screenshots to qa/screenshots/ (git-ignored).
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

import pyotp  # noqa: E402
from django.conf import settings  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from apps.accounts.models import User  # noqa: E402
from apps.catalog.models import Product  # noqa: E402

WIDTHS = [360, 390, 430, 768, 1024, 1440, 1920]
PUBLIC = ["/", "/shop/", "/vehicles/", "/vehicles/ford/ranger/", "/services/", "/services/lighting-upgrades/",
          "/builds/", "/about/", "/contact/", "/quote/", "/customise/", "/cart/", "/returns/", "/faq/",
          "/search/?q=led", "/orders/track/", "/account/login/", "/account/register/", "/no-such-page/"]
DASHBOARD = ["/dashboard/", "/dashboard/orders/", "/dashboard/products/", "/dashboard/inventory/",
             "/dashboard/customers/", "/dashboard/enquiries/", "/dashboard/quotes/", "/dashboard/builds/",
             "/dashboard/media/", "/dashboard/reviews/", "/dashboard/analytics/", "/dashboard/settings/", "/dashboard/staff/",
             "/dashboard/manage/pages/"]

CHECK_JS = r"""() => {
  const W = innerWidth, issues = [];
  const docW = document.documentElement.scrollWidth;
  if (docW > W + 1) issues.push(`horizontal scroll (${docW}px)`);
  const hdr = document.querySelector('.site-header');
  const h1 = document.querySelector('h1');
  if (hdr && h1 && getComputedStyle(hdr).position === 'fixed' &&
      h1.getBoundingClientRect().top + scrollY < hdr.getBoundingClientRect().bottom - 2) issues.push('h1 under header');
  const clipped = [...document.querySelectorAll('main *')].filter(e => {
    const r = e.getBoundingClientRect();
    if (!r.width || getComputedStyle(e).position === 'fixed') return false;
    for (let a = e.parentElement; a; a = a.parentElement)
      if (/(auto|scroll|hidden|clip)/.test(getComputedStyle(a).overflowX)) return false;
    return r.right > W + 1;
  }).slice(0, 3).map(e => (e.tagName + '.' + (typeof e.className === 'string' ? e.className : '')).slice(0, 60));
  if (clipped.length) issues.push('overflows viewport: ' + clipped.join(' | '));
  const broken = [...document.images].filter(i => i.getAttribute('src') && i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src'));
  if (broken.length) issues.push('broken images: ' + broken.slice(0, 3).join(' | '));
  const tiny = [...document.querySelectorAll('main p, main li, main td, main label, main a, main button')]
    .filter(e => e.offsetHeight && parseFloat(getComputedStyle(e).fontSize) < 11).length;
  if (tiny) issues.push(`${tiny} text elements under 11px`);
  if (W < 768) {
    const small = [...document.querySelectorAll('main a.btn, main button, main input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([tabindex="-1"]), main select')]
      .filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height && r.height < 32; })
      .map(e => (e.tagName + '.' + e.className).slice(0, 40));
    if (small.length) issues.push(`${small.length} tap targets under 32px tall: ` + small.slice(0, 3).join(' | '));
  }
  const overlapsText = [...document.querySelectorAll('main h1, main h2, main h3')].filter(h => h.scrollWidth > h.clientWidth + 2).length;
  if (overlapsText) issues.push(`${overlapsText} headings wider than their box`);
  return issues;
}"""


def owner_credentials():
    """Database work happens before Playwright starts (Django forbids ORM calls inside its event loop)."""
    owner = User.objects.filter(email="owner@motive.test").first()
    if owner is None:
        sys.exit("Run `manage.py seed_dev` first.")
    password = os.environ.get("DEV_OWNER_PASSWORD")
    if not password:
        sys.exit("Set DEV_OWNER_PASSWORD to the password printed by seed_dev.")
    original = (owner.mfa_secret, owner.mfa_enabled)
    if not owner.mfa_secret:
        owner.mfa_secret = pyotp.random_base32()
        owner.mfa_enabled = True
        owner.save(update_fields=["mfa_secret", "mfa_enabled"])
    return owner.email, password, owner.mfa_secret, original


def restore_owner_mfa(creds):
    """Undo the temporary authenticator so the developer can still enrol their own."""
    if creds:
        User.objects.filter(email=creds[0]).update(mfa_secret=creds[3][0], mfa_enabled=creds[3][1])


def owner_login(page, base, creds):
    email, password, secret, _ = creds
    page.goto(base + "/account/login/")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", password)
    page.press("input[name=password]", "Enter")
    page.wait_for_load_state("networkidle")
    if "/login/verify/" in page.url:
        page.fill("input[name=code]", pyotp.TOTP(secret).now())
        page.press("input[name=code]", "Enter")
        page.wait_for_load_state("networkidle")
    page.goto(base + "/dashboard/")
    if "/dashboard/" not in page.url:
        sys.exit(f"Dashboard login failed (ended at {page.url}).")


def buyable_product_url():
    product = (Product.objects.published().exclude(purchase_type__in=[Product.QUOTE_ONLY, Product.SERVICE])
               .filter(price__isnull=False).order_by("-price").first())
    return product.get_absolute_url() if product else None


def fill_cart(page, base, url):
    page.goto(base + url)
    btn = page.locator("form[data-add-to-cart] button[type=submit]").first
    if btn.count():
        btn.click()
        page.wait_for_timeout(800)


def main():
    if getattr(settings, "ENVIRONMENT", "") != "development":
        sys.exit("visual_qa only runs against development settings.")
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8001")
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--only", help="comma-separated paths")
    args = ap.parse_args()
    out_dir = ROOT / "qa"
    shots = out_dir / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)

    report = {}
    product_url = buyable_product_url()
    only = [p.strip() for p in args.only.split(",")] if args.only else []
    needs_owner = not only or any(p.startswith("/dashboard/") for p in only)
    creds = owner_credentials() if needs_owner else None
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))

        if product_url:
            fill_cart(page, args.base, product_url)
        paths = PUBLIC + ([product_url, "/checkout/"] if product_url else [])
        if only:
            paths = only
        dash_ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        dpage = dash_ctx.new_page()
        dpage.on("pageerror", lambda e: errors.append(str(e)))
        dpage.on("console", lambda m: m.type == "error" and errors.append(m.text))
        if creds:
            owner_login(dpage, args.base, creds)
            if not only:
                paths += DASHBOARD

        for path in paths:
            pg = dpage if path.startswith(("/dashboard/", "/account/")) else page
            for w in WIDTHS:
                errors.clear()
                pg.set_viewport_size({"width": w, "height": 900})
                resp = pg.goto(args.base + path, wait_until="networkidle")
                pg.wait_for_timeout(150)
                issues = pg.evaluate(CHECK_JS)
                if resp and resp.status >= 500:
                    issues.insert(0, f"HTTP {resp.status}")
                expected_404 = resp is not None and resp.status == 404
                issues += [f"JS: {e[:160]}" for e in errors if not (expected_404 and "status of 404" in e)]
                if issues:
                    report.setdefault(path, {})[w] = issues
                if args.shots and w in (390, 768, 1440):
                    pg.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))")
                    pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i => i.loading = 'eager')")
                    pg.wait_for_timeout(900)
                    name = (path.strip("/").replace("/", "_").replace("?", "_") or "home") + f"@{w}.png"
                    pg.screenshot(path=str(shots / name), full_page=True)
        browser.close()
    restore_owner_mfa(creds)

    (out_dir / "report.json").write_text(json.dumps(report, indent=2))
    checked = len(paths) * len(WIDTHS)
    print(f"Checked {len(paths)} pages x {len(WIDTHS)} widths = {checked} renders; "
          f"{sum(len(v) for v in report.values())} with issues.")
    for path, by_w in report.items():
        for w, issues in by_w.items():
            print(f"  {path} @{w}: " + "; ".join(issues))


if __name__ == "__main__":
    main()
