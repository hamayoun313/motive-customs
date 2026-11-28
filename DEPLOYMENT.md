# Deployment

> **Status:** nothing has been deployed. No production or staging infrastructure has been created or
> changed. Every step below that touches real infrastructure, money, or a live domain needs the owner's
> explicit approval first.

## 1. Local development

Requirements: Docker Desktop, [uv](https://docs.astral.sh/uv/).

```bash
cd motive
cp .env.example .env              # never commit .env
docker compose up -d              # Postgres on :5433, Mailpit on :1025 (web UI http://localhost:8025)
uv sync
uv run python manage.py migrate
uv run python manage.py seed_dev  # DEV ONLY: content, legacy catalogue, test stock, <role>@motive.test accounts
uv run python manage.py runserver 8001
```

`seed_dev` prints the password for the dev staff accounts. Staff must enrol an authenticator app on first
login. Set `STAFF_REQUIRE_MFA=false` in `.env` only on your own machine if you need to skip that.

Run the tests: `uv run pytest`.
Run the responsive layout check (needs Google Chrome):
`DEV_OWNER_PASSWORD=... uv run --with playwright python scripts/visual_qa.py --shots`

## 2. Stripe (test mode)

1. Create or sign in to the Stripe account. Stay in **Test mode**.
2. Copy the test keys into `.env`: `STRIPE_SECRET_KEY=sk_test_...` and `STRIPE_PUBLISHABLE_KEY=pk_test_...`.
3. Forward webhooks locally with the Stripe CLI:
   `stripe listen --forward-to localhost:8001/webhooks/stripe/`, then put the printed `whsec_...` value in
   `STRIPE_WEBHOOK_SECRET`.
4. Pay with Stripe's test card `4242 4242 4242 4242`. The order turns **Paid** only when the webhook
   arrives.

Events handled: `checkout.session.completed`, `checkout.session.async_payment_succeeded`,
`checkout.session.async_payment_failed`, `checkout.session.expired`, `payment_intent.payment_failed`,
`refund.created`, `refund.updated`, `charge.refund.updated`, `charge.refunded`.

**Live mode** is refused by the code unless `STRIPE_ALLOW_LIVE_MODE=true`. Only switch it on after the owner
has approved going live, the Stripe account is fully verified, and the policies are final.

## 3. Staging and production

The app is a standard container (`motive/Dockerfile`, Gunicorn on port 8000). It runs on any container host,
for example Render, Fly.io, Railway, AWS App Runner/ECS, or DigitalOcean App Platform. The choice of host,
and its cost, is for the owner to approve.

### Required services

* PostgreSQL 15+ (managed, with automated backups)
* S3-compatible object storage (AWS S3, Cloudflare R2, Backblaze B2, and so on) for uploaded media
* An SMTP or transactional email provider (Postmark, SES, Mailgun, Resend, and so on) with SPF and DKIM set up
  for the sending domain
* A scheduler to run `python manage.py expire_reservations` every 5–10 minutes, and
  `python manage.py send_cart_reminders` about once an hour. Reminders go only to customers who opted in,
  and each open cart is reminded once.

### Environment variables

| Variable | Notes |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.settings.prod` (default in the image) |
| `ENVIRONMENT` | `staging` or `production`. Staging always sends `noindex`. |
| `DJANGO_SECRET_KEY` | Long random value; never reuse across environments |
| `DJANGO_ALLOWED_HOSTS` | e.g. `motivecustoms.com.au,www.motivecustoms.com.au` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | e.g. `https://motivecustoms.com.au` |
| `SITE_URL` | Public base URL, used in emails and Stripe return URLs |
| `DATABASE_URL` | `postgres://...` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | Email provider |
| `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET` | Test keys on staging. Live keys only with owner approval. |
| `STRIPE_ALLOW_LIVE_MODE` | `false` until go-live is approved |
| `AWS_STORAGE_BUCKET_NAME`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_REGION_NAME`, `AWS_S3_ENDPOINT_URL`, `AWS_S3_CUSTOM_DOMAIN` | Public media |
| `AWS_PRIVATE_BUCKET_NAME` | Optional separate private bucket for customer enquiry photos. Otherwise the `private/` prefix of the main bucket is used. Either way it **must not** be publicly readable. |
| `STAFF_REQUIRE_MFA` | Leave `true` |
| `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` | Defaults suit HTTPS behind a proxy |
| `LOG_LEVEL` | `WARNING` by default |

Bucket policy: grant public read access only to the public media paths, never to `private/`. If one bucket
is used, apply a policy that allows `s3:GetObject` publicly on everything except `private/*`.

### Release steps

```bash
python manage.py migrate --noinput
python manage.py seed_content          # safe; creates draft policies and real service copy only once
python manage.py import_legacy_catalog --file /path/to/products.json
                                       # optional: imports the old site's products as drafts / quote-only.
                                       # data/products.json sits outside motive/, so it isn't in the image;
                                       # run this locally against the target DB or copy the file in.
python manage.py createowner owner@example.com --invite   # first owner; sends a set-password email
```

**Never run `seed_dev` outside development.** It refuses to, but don't try.

In Stripe (test mode on staging), add a webhook endpoint `https://<host>/webhooks/stripe/` for the events
listed above, and set its signing secret as `STRIPE_WEBHOOK_SECRET`.

### Verified locally

* `docker build` succeeds. The container started with staging settings against the local database, served
  `/`, `/shop/` and static files with HTTP 200, returned the expected security headers, and logged no errors.
* `manage.py check --deploy` reports one item: `SECURE_HSTS_PRELOAD` is not set. That's deliberate,
  because HSTS preload is hard to undo; switch it on once the final domain is confirmed.

## 4. Go-live checklist (owner approval required)

- [ ] Hosting provider and monthly cost approved
- [ ] Domain DNS and HTTPS certificate
- [ ] Business details entered in **Dashboard → Settings**: legal name, ABN (if any), GST registration,
      address, phone, email
- [ ] Shipping, returns, warranty, privacy and terms pages reviewed and approved. They are currently marked
      draft.
- [ ] Delivery rates set (standard delivery is currently disabled and priced at $0)
- [ ] Real stock levels entered (dev test stock exists only in the dev database)
- [ ] Product prices and fitment confirmed (imported fitment is marked unconfirmed)
- [ ] Photo licences confirmed for images carried over from the old site
- [ ] Testimonials verified before publishing (imported unpublished)
- [ ] Email provider configured; trigger a real email (e.g. a password reset) and confirm it arrives. The
      Email log only records whether the provider accepted it, not delivery.
- [ ] Stripe account verified; test-mode purchase and refund rehearsed on staging
- [ ] Database backups and a restore test
- [ ] `STRIPE_ALLOW_LIVE_MODE=true` and live keys, **only after all of the above**
