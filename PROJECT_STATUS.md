# Project status

**Date:** 28 November 2026
**Branch:** `develop/platform`. Local commits only; nothing pushed, nothing deployed.
**Environment:** development machine only, with Stripe in test mode (keys not yet supplied).

## Summary

The static Motive Customs site has been rebuilt as a full e-commerce and business platform: a Django app in
`motive/`, with the original site files left untouched in the repository root. Customers can browse by
vehicle, buy online through Stripe Checkout, request quotes with photos, and manage an account. Staff get a
role-based dashboard with MFA for orders, refunds, stock, products, fitment, customers, enquiries, quotes,
builds, content, media, staff, settings and audit history.

137 automated tests pass. A Playwright sweep of 34 pages at 7 screen widths (360–1920 px) reports no layout
issues apart from Django's development-only debug 404 page. Lighthouse (mobile, dev server) scores
accessibility 100 and best practices 100 on the pages re-measured after fixes. Details are in
`TEST_REPORT.md`.

## What's waiting on the owner

| # | Item | Why it matters |
| --- | --- | --- |
| 1 | **Stripe test keys** (`sk_test_`, `pk_test_`, webhook secret) | Needed for an end-to-end payment test against Stripe. The payment code is tested with a mocked Stripe API and locally signed webhooks. |
| 2 | **Policies**: shipping, returns, warranty, privacy, terms | Published as clearly labelled drafts. They need review and approval; they must not limit rights under the Australian Consumer Law. |
| 3 | **Business details**: legal name, ABN, GST status, address, phone, email | Not invented. Invoices won't say "Tax invoice" until GST, ABN and "tax settings confirmed" are set. |
| 4 | **Delivery rates** | Standard delivery is disabled ($0 placeholder). Pickup and workshop fitting are active. |
| 5 | **Stock levels and prices** | Imported priced products are drafts with zero stock. The dev database has test stock only. |
| 6 | **Fitment confirmation** | Imported vehicle fitment is marked "unconfirmed", so customers are asked for vehicle details. |
| 7 | **Photo licences** | Images from the old site are marked "licence to be confirmed". |
| 8 | **Testimonials** | Three legacy testimonials imported **unpublished**. Publish only if verified. |
| 9 | **Hosting, domain, email provider, storage bucket** | Choice and cost need approval (`DEPLOYMENT.md`). |
| 10 | **Live payments** | Only after all of the above and explicit approval (`STRIPE_ALLOW_LIVE_MODE`). |

## Not built yet

These stay blocked on the owner: a real Stripe test-mode purchase, live payments, a carrier account
(Australia Post or similar — tracking is entered by hand), a third-party analytics tracker and cookie
banner, a real email provider, and any staging or production deploy. CSV product import, bulk publish,
quotes (accept → unpaid order → pay), shipments, enquiry appointment emails, recovery codes, moderated
reviews and opted-in cart reminders are now covered by tests. A failed cart reminder is not marked sent.
Cart merge on login, the wishlist, the low-stock staff email, quote decline, and product duplicate and
archive are covered too.

## Fixes made during testing and QA

* Pickup orders failed checkout: "billing same as delivery" demanded a billing address when there was no
  delivery address.
* Staff role guards: Django's `ModelForm.is_valid()` writes form data onto the instance, so the "last owner"
  and "can't change own role" checks compared against the new value. An owner could demote themselves.
  Fixed and covered by tests.
* Django's built-in admin login skipped MFA and rate limiting. It now redirects to the site login.
* Customer enquiry photos would have been publicly readable on S3. They now use private storage with
  signed URLs.
* Invoices could be titled "Tax invoice" before the owner confirmed tax settings.
* Layout: the mobile hero headline sat under the header; contact, quote and product pages scrolled sideways
  on phones; dashboard and cart tap targets were too small on mobile.
* Accessibility: low-contrast grey and red small text, skipped heading levels, invalid `tablist` role.

## How to resume

1. `cd motive && docker compose up -d && uv run python manage.py runserver 8001`
2. `uv run pytest` should report 137 passed.
3. Work through `TASKS.md`. Anything BLOCKED needs the owner first.
