"""Create the starting website content from the previous static site.

Safe for every environment, including production: it only creates records that don't exist yet and
never overwrites edits made in the dashboard. It contains no test customers, orders or sales.

What it deliberately does NOT create, because the owner hasn't confirmed it:
* Statistics ("years building", "vehicles completed", ratings) — the old site's counters had no
  verified source.
* Testimonials — the three quotes on the old site are imported UNPUBLISHED and unverified.
* Delivery prices — only local pickup and workshop fitting (both free) are active. A delivery method
  is created inactive at $0 for the owner to price.
* ABN, legal name, street address, GST registration.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.commerce.models import ShippingMethod, ShippingZone
from apps.content.models import HomepageSection, NavLink, Page, Testimonial
from apps.core.models import BusinessSettings
from apps.services.models import Service

from ..legacy import static_asset

DRAFT_NOTE = ("**Draft — pending owner approval.** This page is a starting template and has not yet been "
              "reviewed by Motive Customs. Nothing on this page limits your rights under the Australian "
              "Consumer Law.")

SERVICES = [
    ("lighting-upgrades", "Lighting Upgrades", "Headlights & Ambient Lighting",
     "Front headlight upgrades & interior ambient lighting.",
     "We install and supply LED headlight upgrades and retrofits for the front end, plus interior ambient "
     "lighting for any make and model — specced, wired and finished so it looks factory, not aftermarket.",
     "LED headlight upgrades & retrofits\nInterior ambient lighting kits for any car\nSupply & install, any make or model",
     "images/stock/ambient-starlight.jpg", "Car interior with ambient lighting", "lighting"),
    ("body-kits-styling", "Body Kits & Styling", "Spoilers, Lips & Grills",
     "Spoilers, diffusers, front lips & grills.",
     "We supply and install body kits on any make and model, fitted to your specific vehicle — panel gaps, "
     "fitment and finish are checked at every stage so the kit looks factory-integrated, not bolted on.",
     "Spoilers & rear diffusers\nFront lips & splitters\nGrills & styling trim\nAny make or model",
     "images/stock/carbon-spoiler.jpg", "Carbon-look rear spoiler", "bodykits"),
    ("decals-graphics", "Decals & Graphics", "Cut-Vinyl Decals & Graphics",
     "Cut-vinyl decal sets, Ranger/Raptor-style.",
     "Every decal set is designed, cut and installed by our own team — stripe kits and cargo graphics built "
     "around your vehicle's actual panel lines.",
     "Cut-vinyl decal & stripe kits\nCargo box & tailgate graphics\nInstalled bubble-free, in-house",
     "images/stock/raptor-decal-kit.jpg", "Stripe decal kit on a ute", "decals"),
    ("brake-caliper-painting", "Brake Caliper Painting", "Brake Caliper Painting",
     "Calipers painted in any colour to match your build.",
     "Calipers are removed, cleaned, masked and painted to a durable, heat-resistant finish in the colour of "
     "your choice — a small detail that pulls the whole build together.",
     "Any colour, matched to your build\nHeat-resistant, durable finish\nAny make or model",
     "images/stock/caliper-amg-real.jpg", "Painted brake caliper behind an alloy wheel", "calipers"),
    ("exhaust-systems", "Exhaust Systems", "Exhaust Systems",
     "Cat-back and full exhaust systems, supplied and fitted.",
     "We supply and install stainless steel cat-back and full exhaust systems for the Ranger Raptor and Hilux "
     "Revo — direct-fit, bolted to the factory mounting points and checked for clearance and leaks before "
     "handover.",
     "Cat-back & full exhaust systems\nStainless steel, carbon fibre tips\nSupplied and installed in-house",
     "images/stock/exhaust-raptor.jpg", "Dual-tip exhaust on a ute", "exhaust"),
]

HOMEPAGE = [
    dict(kind="hero", eyebrow="", heading="Built for the driven. Styled without limits.",
         subheading="Body Kits. Lighting. Decals & Graphics. Caliper Paint.",
         body="Front Lip Kit\nCaliper Paint\nCarbon Spoiler\nLED Headlights",
         primary_cta_label="Shop Parts", primary_cta_url="/shop/",
         secondary_cta_label="Get Your Custom Quote", secondary_cta_url="/quote/"),
    dict(kind="makes", eyebrow="Shop by vehicle", heading="Find parts for your car",
         subheading="Choose your manufacturer to see parts and services listed for it."),
    dict(kind="anycar", eyebrow="Any Make. Any Model.", heading="Ambient lighting & body kits for *any car*.",
         subheading="Ute, sedan, SUV or hatch — we supply and install ambient lighting, lips, spoilers, "
                    "diffusers and grilles to suit your exact make and model.",
         body="Toyota\nFord\nMercedes-Benz\nBMW\nAudi\nVolkswagen\nHyundai\nKia\nMazda\nNissan\nMitsubishi\nIsuzu\n"
              "Holden\nTesla\n+ Any Other Make",
         primary_cta_label="Customise My Car", primary_cta_url="/customise/",
         secondary_cta_label="Browse The Shop", secondary_cta_url="/shop/"),
    dict(kind="products", eyebrow="From The Shop", heading="Parts & accessories, ready to install.",
         subheading="Lighting, graphics and exterior upgrades sourced and tested by our build team.",
         primary_cta_label="Browse Full Shop", primary_cta_url="/shop/", item_limit=8),
    dict(kind="marquee", body="Body Kits\nLighting Upgrades\nDecals & Graphics\nCaliper Painting\nExhaust Systems"),
    dict(kind="services", eyebrow="What we do", heading="Supplied & installed in-house"),
    dict(kind="categories", eyebrow="Shop by category", heading="Upgrade by category", item_limit=6),
    dict(kind="before_after", eyebrow="Before & after", heading="See the difference"),
    dict(kind="story", eyebrow="Our Approach", heading="We don't just modify vehicles. We engineer *identity*",
         body="— every panel, every finish, every detail built around the driver.",
         primary_cta_label="About Us", primary_cta_url="/about/",
         secondary_cta_label="Visit The Shop", secondary_cta_url="/shop/"),
    dict(kind="process", eyebrow="Our Process", heading="From concept to completion.",
         body="Consultation | We talk through your vision, your vehicle and your budget to map out the build.\n"
              "Design & Quote | You get a detailed quote and visual plan before any work begins — no surprises.\n"
              "Install & Finish | Every part is fitted, aligned and finished by our own team, and checked at every stage.\n"
              "Handover | Full quality inspection, detail finish, and a walkthrough of your finished build."),
    dict(kind="trust", body="Supplied & installed in-house | Our own team fits every part.\n"
                            "Itemised quotes in AUD | Know the cost before any work starts.\n"
                            "Secure checkout | Card payments processed by Stripe.\n"
                            "Dandenong, VIC | Local pickup and workshop fitting available."),
    dict(kind="projects", eyebrow="Recent work", heading="Latest builds"),
    dict(kind="testimonials", eyebrow="Client Word", heading="Builds that speak for themselves."),
    dict(kind="contact", heading="Ready to build something that's actually yours?",
         subheading="Tell us about your vehicle and your vision — we'll send a detailed quote within 48 hours.",
         primary_cta_label="Get Your Custom Quote", primary_cta_url="/quote/",
         secondary_cta_label="Contact The Shop", secondary_cta_url="/contact/"),
    dict(kind="newsletter", eyebrow="Join The Build List", heading="New parts and builds, first.",
         subheading="Occasional emails about new parts and finished builds. Unsubscribe any time."),
]

ABOUT_BODY = """## Our Story

Motive Customs began the way most real shops do — with a personal project that turned into word-of-mouth work, that turned into a full shop. What hasn't changed is the standard: every vehicle that leaves our doors is treated like it's going on our own driveway.

Today we run lighting, body styling, decals & graphics, exhausts and brake caliper painting under one roof, with our own install and detail team — no outsourcing the parts that matter.

## What We Stand For

**No Shortcuts.** Every component is fitted, checked and finished to the same standard — whether it's a $200 upgrade or a full build.

**Everything In-House.** Planning, installation, painting and detail all happen in-house — nothing gets handed off to a third party.

**Honest Timelines.** We quote real timelines based on your build, and keep you updated at every stage — not just at pickup."""

POLICIES = {
    "shipping": ("Shipping & Delivery", """{note}

## Delivery options

The delivery options available for your order, and their prices, are shown at checkout before you pay. Local pickup and fitting at our workshop are available for many items.

## Dispatch times

[Owner to confirm typical dispatch times for in-stock, made-to-order and special-order items.]

## Large and oversized items

Some body kit parts need freight. Where an item can't be sent with standard delivery we'll contact you with a freight quote before dispatch.

## Damaged or missing items

If your order arrives damaged or incomplete, contact us as soon as possible with your order number and photos so we can help."""),
    "returns": ("Returns & Refunds", """{note}

## Your rights under the Australian Consumer Law

Our goods and services come with guarantees that cannot be excluded under the Australian Consumer Law. You are entitled to a replacement or refund for a major failure and compensation for any other reasonably foreseeable loss or damage. You are also entitled to have goods repaired or replaced if they fail to be of acceptable quality and the failure does not amount to a major failure.

## Change-of-mind returns

[Owner to decide whether change-of-mind returns are accepted, the time limit, condition requirements and who pays return shipping. Made-to-order, special-order and installed items may be treated differently — the owner must confirm.]

## How to request a return or refund

Contact us with your order number and a description of the issue. We'll explain the next steps.

## Refund method

Approved refunds are returned to the original payment method."""),
    "warranty": ("Warranty", """{note}

## Consumer guarantees

Nothing in our warranty affects your rights under the Australian Consumer Law. Our goods come with guarantees that cannot be excluded under the Australian Consumer Law.

## Manufacturer warranties

[Owner to confirm any manufacturer warranties that apply to specific products.]

## Workmanship

[Owner to confirm any additional workmanship warranty Motive Customs offers on installation work, its duration and how to make a claim.]"""),
    "privacy": ("Privacy Policy", """{note}

## What we collect

When you place an order, request a quote or create an account we collect the details you give us — such as your name, email, phone number, delivery address, vehicle details and any photos you upload.

## How we use it

We use your information to process orders, prepare quotes, arrange installation, provide customer support and meet legal obligations. We only send marketing emails if you opt in, and you can unsubscribe at any time.

## Payments

Card payments are processed by Stripe. We never see or store your full card number.

## Who we share it with

We share information only as needed with service providers such as our payment processor, email provider, hosting provider and delivery carriers.

## Access and correction

You can view and update your details in your account, or contact us to request access to or correction of your personal information.

## Contact

[Owner to add the privacy contact details.]"""),
    "terms": ("Terms & Conditions", """{note}

## About these terms

These terms apply to purchases from the Motive Customs online store. [Owner to review with a legal adviser before publishing.]

## Prices

Prices are in Australian dollars. The price charged is the price shown at checkout. If a pricing error occurs we will contact you before fulfilling the order.

## Vehicle fitment

Where a product lists vehicle fitment as "confirmation required", we will confirm fitment with you before dispatch or installation.

## Installation bookings

Orders that include installation are scheduled with you after payment.

## Consumer guarantees

Nothing in these terms excludes, restricts or modifies any right or remedy you have under the Australian Consumer Law."""),
}


class Command(BaseCommand):
    help = "Create starting website content (idempotent; never overwrites dashboard edits)."

    @transaction.atomic
    def handle(self, *args, **opts):
        made = []
        b = BusinessSettings.load()
        if not b.tagline:
            b.tagline = "Built for drivers who don't settle."
            b.suburb, b.state = b.suburb or "Dandenong", b.state or "VIC"
            b.save()
            made.append("business defaults")

        for i, (slug, title, eyebrow, summary, desc, features, img, alt, anchor) in enumerate(SERVICES):
            if not Service.objects.filter(slug=slug).exists():
                Service.objects.create(slug=slug, title=title, eyebrow=eyebrow, headline=summary, summary=summary,
                                       description=desc, features=features, sort_order=i, legacy_anchor=anchor,
                                       hero_image=static_asset(img, alt, title))
                made.append(f"service {slug}")

        if not HomepageSection.objects.exists():
            hero_img = static_asset("images/stock/hero-car.jpg", "Customised car in a dark studio", "Homepage hero")
            for i, data in enumerate(HOMEPAGE):
                s = HomepageSection(sort_order=(i + 1) * 10, **data)
                if s.kind == "hero":
                    s.image = hero_img
                s.save()
            made.append("homepage sections")

        if not Page.objects.filter(slug="about").exists():
            Page.objects.create(slug="about", title="About", eyebrow="About Motive Customs",
                                intro="A shop built by people who actually drive what they build.",
                                body=ABOUT_BODY, status=Page.PUBLISHED,
                                hero_image=static_asset("images/stock/garage-workshop.jpg", "Workshop floor"))
            made.append("about page")
        for slug, (title, body) in POLICIES.items():
            if not Page.objects.filter(slug=slug).exists():
                Page.objects.create(slug=slug, title=title, body=body.format(note=DRAFT_NOTE), is_policy=True,
                                    is_draft_policy=True, status=Page.PUBLISHED, show_in_footer=True,
                                    seo_description=f"{title} — Motive Customs (draft pending owner approval)")
                made.append(f"policy {slug} (draft)")

        if not NavLink.objects.exists():
            for i, (label, url) in enumerate([("Shop", "/shop/"), ("Vehicles", "/vehicles/"),
                                              ("Services", "/services/"), ("Builds", "/builds/"),
                                              ("Customise", "/customise/"), ("About", "/about/"),
                                              ("Contact", "/contact/")]):
                NavLink.objects.create(location=NavLink.HEADER, label=label, url=url, sort_order=i)
            for i, (label, url) in enumerate([("All products", "/shop/"), ("Shop by vehicle", "/vehicles/"),
                                              ("Customise your car", "/customise/"), ("Request a quote", "/quote/")]):
                NavLink.objects.create(location=NavLink.FOOTER_SHOP, label=label, url=url, sort_order=i)
            for i, (label, url) in enumerate([("About", "/about/"), ("Services", "/services/"),
                                              ("Builds", "/builds/"), ("Contact", "/contact/")]):
                NavLink.objects.create(location=NavLink.FOOTER_COMPANY, label=label, url=url, sort_order=i)
            for i, (label, url) in enumerate([("Track an order", "/orders/track/"), ("FAQ", "/faq/"),
                                              ("Shipping", "/shipping/"), ("Returns & refunds", "/returns/"),
                                              ("Warranty", "/pages/warranty/"), ("Privacy", "/privacy/"),
                                              ("Terms", "/terms/")]):
                NavLink.objects.create(location=NavLink.FOOTER_HELP, label=label, url=url, sort_order=i)
            made.append("navigation")

        if not ShippingZone.objects.exists():
            zone = ShippingZone.objects.create(name="Australia", states="", sort_order=0)
            ShippingMethod.objects.create(name="Local pickup — Dandenong", kind=ShippingMethod.PICKUP, zone=zone,
                                          description="Collect from our workshop. We'll email when it's ready.",
                                          base_rate=0, allows_oversized=True, sort_order=0)
            ShippingMethod.objects.create(name="Fitted at our workshop", kind=ShippingMethod.INSTALL, zone=zone,
                                          description="We'll contact you to book a fitting time.",
                                          base_rate=0, allows_oversized=True, sort_order=1)
            ShippingMethod.objects.create(name="Standard delivery", kind=ShippingMethod.STANDARD, zone=zone,
                                          description="Rate to be set by the owner before activating.",
                                          base_rate=0, is_active=False, sort_order=2)
            made.append("shipping (pickup + workshop active; delivery inactive until priced)")

        legacy_quotes = [
            ("Motive Customs turned my truck into something I couldn't stop looking at. Every detail was exactly "
             "what we discussed in the quote.", "J. Ramirez", "Ranger Build"),
            ("Professional from the first call to the final walkthrough. The lighting rig alone was worth the trip.",
             "D. Okafor", "Off-Road Package"),
            ("They treated my car like it was theirs. The decals and lighting work are better than factory.",
             "S. Marchetti", "Full Custom Build"),
        ]
        for quote, name, vehicle in legacy_quotes:
            if not Testimonial.objects.filter(customer_name=name).exists():
                Testimonial.objects.create(quote=quote, customer_name=name, vehicle=vehicle, is_published=False,
                                           permission_confirmed=False,
                                           source="Shown on previous website — authenticity and permission NOT verified")
                made.append(f"testimonial {name} (unpublished)")

        self.stdout.write(self.style.SUCCESS("Created: " + (", ".join(made) if made else "nothing (already seeded)")))
