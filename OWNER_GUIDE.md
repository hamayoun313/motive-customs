# Owner guide: running Motive Customs

This guide is for the business owner and staff. It explains the day-to-day jobs in the admin dashboard
at `/dashboard/`. Nothing here needs technical knowledge.

> The platform currently runs only on a development computer, with **test data** and **Stripe test mode**.
> A yellow "Development environment" bar at the top of the dashboard means you aren't looking at the live
> store. See `DEPLOYMENT.md` for what's needed to go live.

## Signing in

1. Go to `/account/login/` and sign in with your email and password.
2. The first time, you'll be asked to set up an **authenticator app** (Google Authenticator, Microsoft
   Authenticator, 1Password, and so on). Scan the QR code and enter the 6-digit code. Every staff member
   has to do this; it protects customer and payment data.
3. Afterwards you'll enter a fresh 6-digit code each time you sign in.

Lost your phone? Sign in with one of the recovery codes shown when you turned two-step verification on
(each code works once). From **Account → Security** you can generate a new set if you still have the app.
Another Owner can also reset your authenticator from **Staff → (your name) → Reset two-step verification**.

## First things to set up

| Where | What to do |
| --- | --- |
| **Settings** | Enter the business and legal name, contact phone and email, the address that receives order alerts, the shop address, trading hours, and social links. Only tick **GST registered**, enter an **ABN** and tick **Tax settings confirmed** if they're real. Invoices say "Tax invoice" only when those are set. You can also pause the shop (**Store open**) or show a checkout notice. |
| **Delivery methods / Shipping zones** | Pickup and workshop fitting are on. **Standard delivery is off and set to $0** until you choose real rates. |
| **Manage → Pages** | The Shipping, Returns, Warranty, Privacy and Terms pages are **drafts** written as placeholders. Have them reviewed (ideally by someone familiar with Australian Consumer Law), edit them, then untick "Draft policy". Until then the site labels them as pending approval. |
| **Manage → Testimonials** | The three testimonials from the old website were imported **unpublished**. Publish one only if you can confirm it's a genuine customer quote. |
| **Staff** | Invite your team. Each person gets an email to set their own password. |

## Products

* **Products → New product.** Fill in the name, price, category and description, then add images and
  variants (for example colour or finish). The **Purchase type** controls whether customers can buy online
  or must request a quote.
* **Fitment:** link the product to vehicles (make, model, years). Mark a fitment **Verified** only once
  you've confirmed it. Unverified fitment shows customers "Confirm before purchase", and they're asked for
  their vehicle details at checkout.
* **Status:** *Draft* products are hidden from the shop. *Published* products are visible.
* **Reviews** lists customer reviews. They stay hidden until you press Publish. Only someone who has paid
  for that product can submit one, and nothing is invented or imported.
* **Bulk actions and CSV import** are on the Products list.
* Products imported from the old site are either *quote only* (they had no price) or *draft* (they had a
  price but no stock). Check each one before publishing.

## Stock (Inventory)

* **Inventory** shows on-hand, reserved (in someone's checkout) and available quantities.
* Use **Adjust** to record deliveries, damage or stocktake corrections. Every change is logged with who
  made it and why.
* When someone starts paying, their items are reserved. If they don't finish within about 30 minutes, the
  reservation is released automatically.

## Orders

* An order becomes **Paid** only when Stripe confirms the payment. No one can mark an order paid by hand,
  and the customer's "thank you" page doesn't do it either.
* Open an order to update its status (processing, awaiting stock, ready for pickup, shipped, delivered,
  completed, cancelled), add tracking, write
  internal notes, and print a packing slip or invoice. Status changes can email the customer.
* **Refunds:** on the order page, enter the amount and reason, tick the confirmation box, and choose whether
  to put the items back into stock. Refunds go back to the customer's card through Stripe. You can't refund
  more than was paid.

## Enquiries and quotes

* Quote requests and contact messages appear under **Enquiries**, as a board or a list. Customer photos are
  private, so only signed-in staff can open them.
* Move an enquiry through the stages (New → Contacted → Under review → Quote prepared/sent → Negotiating →
  Accepted/Declined → Scheduled → Completed). Setting it to *Scheduled* with a date can email the customer
  an appointment confirmation.
* **Create quote** from an enquiry, add line items (parts, labour, paint), then **Send**. The customer gets
  a private link where they can accept or decline. Once it's accepted, **Convert** turns it into an order
  the customer can pay online. You can also record an acceptance yourself if it came by phone.

## Builds gallery

* **Builds → New build.** Add before and after photos and a description. Publish only genuine Motive Customs
  work, never stock photos or another shop's images.

## Media library

* Upload images under **Media**. They're automatically resized and converted to a web-friendly format.
  Always fill in the *alt text* (a short description), which helps accessibility and Google.
* Images still used by a product or page can't be deleted until they're removed from there.
* Images carried over from the old website are labelled "licence to be confirmed". Check you have the
  rights to each one.

## Customers

* **Customers** lists everyone who has registered or ordered, with spend and order history. You can add
  private notes and tags.
* The CSV export includes personal information. Handle it carefully and delete copies you no longer need.

## Reports

* **Overview** and **Analytics** show only real orders and enquiries recorded in the system. Nothing is
  estimated or padded.

## Staff roles

| Role | Can do |
| --- | --- |
| Owner | Everything, including managing staff |
| Administrator | Everything except managing staff |
| Sales manager | Orders, payments (view), customers, enquiries, quotes, discounts, analytics |
| Inventory manager | Products, vehicles and fitment, stock, media |
| Content editor | Pages, homepage, services, builds, media |
| Fulfilment staff | View and update orders, view stock |
| Customer support | Orders (view), customers, enquiries, quotes |

Only Owners can add staff or change roles. Nobody can change their own role, and the last Owner can't be
removed.

## Emails

**Dashboard → Email log** lists every email the system tried to send. "Accepted by provider" means the
email service took the message. It doesn't prove the customer received it.

## Getting help

The technical documentation is in `ARCHITECTURE.md` (how it works), `DEPLOYMENT.md` (hosting and going live)
and `PROJECT_STATUS.md` (what's done and what's waiting on you).
