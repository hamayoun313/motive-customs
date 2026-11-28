# Architecture

Motive Customs is a single Django application (a "modular monolith") in `motive/`. The original static
site in the repository root (`index.html`, `shop.html`, `css/`, `js/`, `images/`, `data/`) is left untouched;
its copy, imagery and product data were imported into the new platform, and its old `.html` URLs redirect
(301) to the new pages.

## Stack

| Concern | Choice |
| --- | --- |
| Language / framework | Python 3.14, Django 6.1, Django REST Framework |
| Database | PostgreSQL 17 (local: Docker on port 5433) |
| Payments | Stripe Checkout (hosted page) + signed webhooks, **test mode only** |
| Media | Local disk in development; S3-compatible storage in staging/production |
| Email | SMTP (local: Mailpit on 1025, web UI on 8025); every send is logged in `EmailLog` |
| Static files | WhiteNoise with hashed, compressed files |
| Server | Gunicorn in a Docker image (`motive/Dockerfile`) |
| Locale | `en-AU`, `Australia/Melbourne`, AUD |

## Apps (`motive/apps/`)

| App | Responsibility |
| --- | --- |
| `core` | Business settings, audit log, RBAC permission codes, security-header middleware, rate limiting, CSV safety, management commands |
| `accounts` | Email-based user model, roles, TOTP MFA, addresses, saved vehicles, wishlist, customer notes and tags |
| `vehicles` | Makes, models and generations (year ranges) |
| `catalog` | Products, variants, images, videos, specs, brands, categories, vehicle fitment, moderated reviews |
| `inventory` | Stock movements (ledger) and checkout reservations |
| `commerce` | Cart, pricing engine (discounts, shipping, GST), checkout, orders, shipments, order events |
| `payments` | Stripe Checkout sessions, webhook processing, refunds, idempotency records |
| `services` | Services, enquiries and quote requests (with private photo uploads), quotes and quote items |
| `gallery` | Completed builds with before/after images |
| `content` | Pages, homepage sections, FAQs, articles, navigation, announcements, testimonials, redirects, media library, newsletter |
| `notifications` | Transactional email templates and the email log |
| `storefront` | Public website views, templates, sitemap, SEO |
| `dashboard` | Staff back office (`/dashboard/`) |
| `api` | REST API (`/api/v1/`), OpenAPI schema for staff |

## Key flows

### Checkout and payment

1. The cart stores variant IDs and quantities only. Prices are always recalculated on the server from the
   database (`commerce/pricing.py`); prices submitted by the browser are ignored.
2. `place_order()` re-prices the cart, validates stock and fitment details, creates the order and
   **reserves** stock (`StockReservation`). A fingerprint (`checkout_key`) stops double submissions from
   creating duplicate orders.
3. `create_checkout_session()` creates a Stripe Checkout Session with an idempotency key. The customer pays
   on Stripe's hosted page; card details never reach this server.
4. Stripe calls `/webhooks/stripe/`. The signature is verified, the event ID is stored once
   (`StripeEvent`, so retries are no-ops), and the amount and currency are compared with the order.
   Only then is the order marked **Paid** and the reserved stock **committed**.
5. The success page only displays status; it never marks anything paid.
6. Unpaid checkouts expire (`expire_reservations`, run every 5–10 minutes), which releases the stock.
7. Refunds are issued from the dashboard through the Stripe API with idempotency keys. They can't exceed the
   amount still refundable and can optionally restock items.

Live Stripe keys are refused unless `STRIPE_ALLOW_LIVE_MODE=true` (owner approval required). Live-mode
webhook events are rejected under the same rule.

### Access control

* Roles: Owner, Administrator, Sales manager, Inventory manager, Content editor, Fulfilment staff,
  Customer support, Customer. Each role maps to a set of permission codes in `core/permissions.py`.
* Every dashboard view and staff API endpoint checks the permission code on the server
  (`dashboard/access.py: staff_required`, `api/permissions.py`). The navigation only shows permitted screens,
  but that is cosmetic.
* Staff must enrol an authenticator app (TOTP) before using the dashboard (`STAFF_REQUIRE_MFA`, on by
  default). TOTP codes cannot be reused. Eight one-time recovery codes are hashed and shown once at enrolment.
  A staff MFA reset deletes them.
* Only Owners can manage staff. Staff cannot change their own role, and the last active Owner cannot be
  demoted or deactivated.
* Django's built-in admin (`/django-admin/`) is reserved for emergencies and Django superusers. Its login
  is redirected to the site login, so it also requires MFA.
* Sensitive actions (role changes, refunds, stock adjustments, settings, deletions, exports) are written to
  the audit log.

### Media

* Uploaded images are verified with Pillow, re-encoded (which strips metadata and any embedded payloads),
  and saved as WebP in web and thumbnail sizes. SVG and non-image files are rejected.
* Media that is still referenced by products, services, builds or content cannot be deleted.
* Customer enquiry photos use a separate **private** storage. Locally it's `motive/private_media/`, which is
  never served. In production it's the `private/` prefix of the bucket, or `AWS_PRIVATE_BUCKET_NAME`, with
  signed URLs that expire after 5 minutes. Staff view these photos through a permission-checked dashboard
  URL.

### Security headers

`core/middleware.py` sets a strict Content Security Policy with no inline scripts; JavaScript is wired up
through `data-` attributes. It also sets `X-Frame-Options: DENY`, a strict referrer policy and a permissions
policy, and adds `noindex` to account, cart, checkout and dashboard pages. The production settings enable
HTTPS redirect, HSTS and secure cookies.

## Data safety

* `seed_dev` refuses to run unless `ENVIRONMENT` is `development` or `test`. Test products, stock and staff
  accounts can't be created in production by accident.
* `seed_content` (safe in any environment) creates the real service copy from the old site, and policy pages
  that are clearly marked **Draft — pending owner approval**. Legacy testimonials are imported as
  **unpublished and unverified**. No statistics, ABN, address or warranty terms are invented.
* `createowner` creates the first owner. The password is typed interactively, or an invite email is sent.
  No passwords are hard-coded.

## Directory map

```
motive/
  config/settings/{base,dev,test,prod}.py
  apps/...                 # see table above
  templates/{storefront,accounts,dashboard,emails}/
  static/{css,js,images}/  # style.css is the original site's stylesheet; store.css and dashboard.css extend it
  tests/                   # pytest suite
  scripts/visual_qa.py     # responsive layout checks + screenshots (dev only)
  Dockerfile, docker-compose.yml (local Postgres + Mailpit only)
```
