# Task checklist

Status key:
* **NOT STARTED**: no work done.
* **IN PROGRESS**: partly built.
* **IMPLEMENTED**: built, but not covered by automated tests.
* **TESTED**: covered by passing automated tests (`motive/tests/`).
* **VERIFIED**: tested, and also checked by rendering it in a real browser against the running server.
* **BLOCKED**: waiting on the owner or an external account.

Last updated: 28 Nov 2026 (branch `develop/platform`, local only, not pushed).

## Phase 1: Audit and architecture
| Task | Status | Notes |
| --- | --- | --- |
| Audit existing static site | IMPLEMENTED | Site kept as-is in repo root; copy, images and `data/products.json` imported |
| Development branch, existing work preserved | VERIFIED | `develop/platform`; the user's untracked `.DS_Store` left alone |
| Architecture and stack decision | IMPLEMENTED | `ARCHITECTURE.md` |

## Phase 2: Backend, database, authentication
| Task | Status | Notes |
| --- | --- | --- |
| Django project, Postgres, settings per environment | TESTED | dev / test / prod settings; `.env` loaded in dev only |
| Email login, registration, email verification | TESTED | |
| Password reset (no account enumeration) | TESTED | |
| Staff TOTP MFA, enforced; replay protection | TESTED | |
| MFA recovery codes | TESTED | Hashed, shown once, single use; staff MFA reset deletes them |
| Login rate limiting | TESTED | |
| RBAC roles and permission codes enforced on the server | TESTED | 7 staff roles + customer |
| Audit log | TESTED | |
| Django admin login forced through the MFA login | TESTED | |

## Phase 3: Design system
| Task | Status | Notes |
| --- | --- | --- |
| Dark luxury palette keeping brand red `#d61f26` | VERIFIED | Small red text uses `#f0444b` for contrast; buttons keep the brand red |
| Storefront and dashboard CSS, responsive | VERIFIED | Checked at 360, 390, 430, 768, 1024, 1440 and 1920 px |
| Accessibility (contrast, headings, ARIA, focus, skip link) | VERIFIED | Lighthouse accessibility 100 on home and product pages after fixes |

## Phase 4: Catalogue and vehicle fitment
| Task | Status | Notes |
| --- | --- | --- |
| Products, variants, images, videos, specs, brands, categories | TESTED | |
| Makes, models, generations; fitment with verified/unconfirmed status | TESTED | Imported fitment is UNCONFIRMED |
| Shop-by-vehicle selector, vehicle pages, search and suggestions | VERIFIED | |
| Legacy catalogue import (15 products) | TESTED | Unpriced → quote-only; priced → draft with zero stock |

## Phase 5: Admin dashboard and products
| Task | Status | Notes |
| --- | --- | --- |
| Dashboard shell, navigation by permission, overview metrics | VERIFIED | Metrics come only from real records |
| Product editor, duplicate, archive, bulk actions, CSV import | TESTED | Bulk publish skips products with no price. CSV import creates a draft |
| Generic resource screens (categories, brands, vehicles, pages, FAQs, etc.) | TESTED | Render tests for every registered resource |

## Phase 6: CMS and media
| Task | Status | Notes |
| --- | --- | --- |
| Pages, homepage sections, FAQs, articles, nav, announcements, redirects | TESTED | |
| Media library: validation, re-encoding to WebP, thumbnails | TESTED | |
| In-use media protected from deletion | TESTED | |
| Draft policy pages clearly labelled; ACL statement | TESTED | **Owner approval needed** |

## Phase 7: Storefront and product pages
| Task | Status | Notes |
| --- | --- | --- |
| Home, shop, product, services, builds, about, contact, quote, customise, FAQ, policies, 404 | VERIFIED | |
| Legacy `.html` URLs redirect (301) | TESTED | |
| SEO: titles, meta, canonical, sitemap, robots, structured data | TESTED | robots blocks crawlers outside production by design |
| Product reviews | VERIFIED | Paid customers only; hidden until staff publish; no seeded reviews. Product page and the reviews screen checked at 7 widths |

## Phase 8: Cart and checkout
| Task | Status | Notes |
| --- | --- | --- |
| Cart (session + account merge), quantity limits | TESTED | |
| Server-side pricing; browser prices ignored | TESTED | |
| Discounts, shipping options, GST calculation | TESTED | Delivery rates are placeholders; **owner to set** |
| Stock reservation, overselling prevented, expiry release | TESTED | |
| Duplicate-submission protection | TESTED | |
| Abandoned-cart recovery emails | TESTED | One email, only if the customer opted in. A failed send is left unmarked and retried (`send_cart_reminders`) |

## Phase 9: Stripe (test mode)
| Task | Status | Notes |
| --- | --- | --- |
| Checkout Session creation with idempotency keys | TESTED | Stripe API mocked |
| Signed webhook verification, event dedupe, amount check | TESTED | Webhooks signed locally with the test secret |
| Live keys and live events refused without approval | TESTED | |
| Refunds (partial, restock, limits, permission) | TESTED | Stripe API mocked |
| End-to-end payment against Stripe's test environment | **BLOCKED** | Needs Stripe test keys from the owner (`DEPLOYMENT.md` §2) |
| Live payments | **BLOCKED** | Needs owner approval and a verified merchant account |

## Phase 10: Orders, inventory, shipping
| Task | Status | Notes |
| --- | --- | --- |
| Order lifecycle, events timeline, status emails | TESTED | |
| Shipments and tracking | TESTED | Manual carrier and tracking; marks the order shipped and emails the customer |
| Packing slip and invoice (tax invoice only when GST + ABN confirmed) | TESTED | |
| Inventory ledger, adjustments, low-stock filters, CSV, low-stock email | TESTED | Staff are emailed after payment when a variant drops to its threshold | |
| Carrier integrations (Australia Post, Sendle, etc.) | **BLOCKED** | Needs a carrier account chosen by the owner. Tracking is entered by hand until then |

## Phase 11: Accounts and CRM
| Task | Status | Notes |
| --- | --- | --- |
| Customer account: orders, addresses, vehicles, wishlist, enquiries, profile, security | TESTED | |
| Staff customer views: notes, tags, spend, CSV (formula-safe) | TESTED | |

## Phase 12: Services and quotes
| Task | Status | Notes |
| --- | --- | --- |
| Services from the old site | TESTED | |
| Quote and contact forms, honeypot, rate limit, photo uploads | TESTED | |
| Enquiry photos in private storage, staff-only access | TESTED | |
| Enquiry pipeline (board and list), appointment emails | TESTED | Scheduling with notify sends the appointment email |
| Quotes: items, send, customer accept/decline, convert to order | TESTED | Decline; accept, convert to an unpaid order, then pay through Checkout |

## Phase 13: Gallery
| Task | Status | Notes |
| --- | --- | --- |
| Builds with before/after images | VERIFIED | Empty until the owner adds genuine builds; nothing fabricated |

## Phase 14: Promotions, analytics, notifications
| Task | Status | Notes |
| --- | --- | --- |
| Discount codes | TESTED | |
| Newsletter sign-up with consent | TESTED | |
| Analytics dashboard from real data | VERIFIED | |
| Transactional emails + email log | TESTED | Local mail backend; delivery through a real provider **BLOCKED** on provider choice |
| Third-party analytics (GA, etc.) / cookie banner | **BLOCKED** | No tracker is loaded. A banner waits on the owner choosing one |

## Phase 15: Security, SEO, performance
| Task | Status | Notes |
| --- | --- | --- |
| CSP (no inline JS), frame denial, secure cookies, HSTS in production | TESTED | |
| CSV formula injection, rich-text escaping, upload validation | TESTED | |
| `check --deploy` | VERIFIED | Only HSTS preload outstanding (owner decision) |
| Lighthouse (mobile, dev server) | VERIFIED | See `TEST_REPORT.md`; production performance not measured |

## Phase 16: Tests and end-to-end checks
| Task | Status | Notes |
| --- | --- | --- |
| Automated test suite | TESTED | 137 tests passing |
| Browser end-to-end (Playwright) layout checks | VERIFIED | `motive/scripts/visual_qa.py` |
| End-to-end checkout through real Stripe test mode | **BLOCKED** | Stripe test keys |

## Phase 17: Visual QA
| Task | Status | Notes |
| --- | --- | --- |
| 7 widths × 34 pages (storefront, checkout, dashboard) | VERIFIED | Screenshots inspected; issues found were fixed. Product, reviews and account security rechecked after later changes: 0 issues |

## Phase 18: Documentation, staging, readiness
| Task | Status | Notes |
| --- | --- | --- |
| `PROJECT_STATUS.md`, `IMPLEMENTATION_PLAN.md`, `ARCHITECTURE.md`, `TEST_REPORT.md`, `DEPLOYMENT.md`, `OWNER_GUIDE.md`, `TASKS.md` | IMPLEMENTED | |
| Dockerfile; image builds and serves with staging settings locally | VERIFIED | |
| Staging deployment | **BLOCKED** | Needs owner approval of host and cost |
| Production | **BLOCKED** | Owner approval required |
