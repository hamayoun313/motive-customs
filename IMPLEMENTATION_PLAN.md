# Implementation plan

The roadmap the platform was built against, with the current state of each phase. Task-level statuses
live in `TASKS.md`.

| Phase | Scope | State |
| --- | --- | --- |
| 1. Audit and architecture | Inventory the static site; pick the stack; branch | Done |
| 2. Backend, database, auth | Django + Postgres, email auth, MFA, recovery codes, RBAC, audit log | Done |
| 3. Design system | Dark palette keeping brand red; storefront and dashboard CSS | Done, verified at 7 widths |
| 4. Catalogue and fitment | Products, variants, vehicles, fitment, legacy import | Done |
| 5. Admin dashboard and products | Dashboard shell, product editor, bulk, CSV import | Done |
| 6. CMS and media | Pages, homepage, FAQs, nav, media library | Done |
| 7. Storefront | All public pages, SEO, redirects, moderated reviews | Done |
| 8. Cart and checkout | Server pricing, discounts, shipping, GST, reservations, opted-in cart reminders | Done |
| 9. Stripe test mode | Checkout Sessions, webhooks, refunds | Done with mocks; live test **blocked on keys** |
| 10. Orders, inventory, shipping | Lifecycle, documents, stock ledger, manual shipments | Done (carrier APIs blocked on an account) |
| 11. Accounts and CRM | Customer account; staff customer views | Done |
| 12. Services and quotes | Enquiries, private photos, quotes, conversion, appointment email | Done and tested |
| 13. Gallery | Before/after builds | Done (no fabricated content) |
| 14. Promotions, analytics, notifications | Discounts, newsletter, analytics, emails | Done (real email provider pending) |
| 15. Security, SEO, performance | Headers, CSP, upload safety, Lighthouse | Done on dev; production performance not measured |
| 16. Tests | pytest suite; Playwright layout checks | 137 tests passing |
| 17. Visual QA | 34 pages × 7 widths, screenshots inspected | Done |
| 18. Docs, staging, readiness | Docs, Dockerfile | Docs done; image verified locally; **staging blocked on approval** |

## Next steps (in order)

1. Owner supplies Stripe **test** keys, then rehearse a purchase and refund end to end (`DEPLOYMENT.md` §2).
2. Owner reviews the draft policies and enters business details; set delivery rates.
3. Approve a host; deploy to staging with test keys and a private media bucket.
4. Choose a carrier account and, separately, whether any analytics tracker should be added.
5. Go-live checklist in `DEPLOYMENT.md` §4, then live keys with explicit approval.
