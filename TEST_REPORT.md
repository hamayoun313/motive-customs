# Test report

**Date:** 28 November 2026, branch `develop/platform`
**Machine:** macOS, Python 3.14.9, Django 6.1.3, DRF 3.18.3, stripe-python 17.1.0, PostgreSQL 17 (Docker)

Every number here comes from a command that was actually run. Nothing was estimated.

## 1. Automated tests (pytest)

Command: `cd motive && uv run pytest`
Result: **137 passed, 0 failed, 0 skipped** (11.3 s)

| File | Tests | Covers |
| --- | --- | --- |
| `tests/test_smoke.py` | 40 | Every public page returns 200; legacy `.html` redirects; 404; every published product page; drafts hidden; draft policies labelled and `noindex`; the owner can open every dashboard screen and every generic resource form; no inline scripts in dashboard HTML |
| `tests/test_rbac.py` | 27 | Anonymous users redirected; customers get 403; staff without MFA sent to enrolment; role-by-screen matrix (16 cases); navigation hides forbidden screens; only owners manage staff; last owner can't be demoted; no self role change; staff API and schema permissions; Django admin login goes through the MFA login |
| `tests/test_checkout.py` | 15 | Browser-submitted prices ignored; order unpaid until webhook; success page can't mark paid; signed webhook marks paid and commits stock exactly once (retry is idempotent, no duplicate email); amount mismatch rejected; unsigned or forged webhooks rejected; live-mode events rejected; overselling prevented; abandoned checkout releases stock; resubmission reuses the order; missing keys fail safely; live keys blocked; quote-only products can't be bought; refund with restock and limits; refund permission; tax-invoice labelling |
| `tests/test_operations.py` | 20 | Discount applied server-side; unknown code rejected; GST component; newsletter consent; stock adjustment audit, no negative stock, no forged "sale" movements; fulfilment status email; staff can't mark orders paid; single-use email verification; all customer account pages; saving address and vehicle; CSV formula safety in customer export |
| `tests/test_accounts.py` | 8 | Registration and welcome email; login and logout (logout is POST-only); staff TOTP step; TOTP replay blocked; login rate limit; password reset without account enumeration; customers see only their own orders; new staff get a set-password email |
| `tests/test_security.py` | 11 | CSV formula neutralising; rich-text escaping; security headers; non-images and SVG rejected; uploads re-encoded to WebP; contact honeypot; enquiry photos staff-only, private storage, `Cache-Control: private`; in-use media can't be deleted; `seed_dev` refuses outside development; settings changes audited |
| `tests/test_remaining.py` | 16 | Recovery codes (single use, shown once, cleared on staff reset); reviews hidden until publish and escaped; cart reminder only with marketing consent, and a failed send is retried; guest cart merges on login; wishlist toggle; low-stock staff email after payment; quote accept and decline; quote accept → unpaid order → mocked Checkout; shipment and tracking email; enquiry appointment email; bulk publish; CSV import; duplicate and archive |

How Stripe is tested: the Stripe API client is replaced with a fake that records requests, which checks
amounts and idempotency keys. Webhooks are signed with HMAC-SHA256 using the test webhook secret, exactly as
Stripe signs them, and go through the real verification code. **No request was made to Stripe's servers.**
An end-to-end payment with real Stripe test keys hasn't been run, because no keys have been supplied.

Bugs found by these tests and fixed: the pickup checkout billing bug, the staff role-guard bug, the
admin-login MFA bypass, and the premature tax-invoice label. See `PROJECT_STATUS.md`.

## 2. Responsive layout (Playwright + Google Chrome, headless)

Command: `uv run --with playwright python scripts/visual_qa.py --shots`

* 34 pages (19 public, a product page, cart, checkout with an item, and 13 dashboard screens signed in as
  owner through the real password + TOTP login) × 7 widths (360, 390, 430, 768, 1024, 1440, 1920 px) =
  **238 renders**.
* Checks per render: horizontal scrolling, elements past the viewport, headings under the fixed header,
  broken images, text under 11 px, tap targets under 32 px on phones, headings overflowing their box,
  JavaScript errors.
* **Final run: 0 issues**, apart from Django's development-only debug 404 page (a `<code>` block 427 px
  wide). The production 404 page was checked separately in the production-settings container: 0 issues.
* Screenshots at 390, 768 and 1440 px were opened and inspected by eye, including home, shop, product,
  cart, checkout, the dashboard overview, orders on mobile, and the 404 page.

Issues found and fixed: mobile hero under the header; sideways scrolling on contact, quote and product pages
at 360–390 px (map iframe width, non-wrapping button text, fitment pill); small dashboard, cart and
"request installation" tap targets.

## 3. Lighthouse 12 (mobile emulation, local dev server)

The dev server runs Django `runserver` with `DEBUG=True`, no compression and no CDN, so **performance
numbers are not representative of production**. Accessibility, best practices and SEO audits don't depend
on the server. SEO is 69 everywhere because `robots.txt` deliberately blocks crawlers outside production
(`is-crawlable`); that audit is expected to pass in production but **hasn't been measured there**.

| Page | Performance | Accessibility | Best practices | SEO | LCP | CLS |
| --- | --- | --- | --- | --- | --- | --- |
| Home (after fixes) | 90 | 100 | 100 | 69 | 3.5 s | 0 |
| Product (after fixes) | 91 | 100 | 100 | 69 | 3.4 s | 0 |
| Shop (before contrast/heading fixes) | 96 | 94 | 100 | 69 | 2.3 s | 0.025 |
| Quote (before contrast/heading fixes) | 98 | 94 | 100 | 69 | 2.0 s | 0 |

Accessibility issues found and fixed: brand red and grey used for small text below 4.5:1 contrast, skipped
heading levels in the footer and home sections, and an invalid `role="tablist"` on product details. Shop and
quote weren't re-measured after the fixes, which are site-wide CSS and template changes.

## 4. Deployment checks

* `manage.py check`: no issues.
* `manage.py check --deploy` (production settings): only `security.W021` (HSTS preload not enabled). That's
  intentional until the domain is final.
* `manage.py spectacular --validate`: 0 errors, 1 cosmetic enum-naming warning.
* `docker build`: succeeds. The container was run with staging settings against the local database: `/`,
  `/shop/`, `/account/login/` and static files returned 200, `/dashboard/` redirected to login, unknown paths
  returned 404. It sent CSP, `X-Frame-Options: DENY` and a strict referrer policy, and logged no errors.

## 5. Not tested yet

* A real Stripe test-mode payment and refund (blocked on keys).
* Email delivery through a real provider. Emails were checked with Django's in-memory backend only.
* The one-time recovery-code list (shown only in the session that enables MFA). The account security page,
  which lists how many codes remain, was checked: `visual_qa.py --only /account/security/` — 7 widths, 0 issues.
  The same day, the product page and `/dashboard/reviews/` were checked the same way (14 renders, 0 issues).
  The earlier 238-render sweep predates the review styles, except the product page was rechecked.
* Production performance, and cross-browser checks beyond Chrome (Safari and Firefox not tested).
* Load and concurrency testing beyond database row locking in the reservation code.
