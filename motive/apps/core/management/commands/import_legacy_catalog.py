"""Import the real product list from the previous static site (data/products.json).

These are genuine Motive Customs listings, so they are imported as real catalogue data — but with
safe defaults the owner must review:

* Products without a price become "Quote only" and are published (same as the old site).
* Priced products are imported as DRAFTS with stock tracking on and zero stock, because the old
  site held no stock information. Set stock and publish them from the dashboard.
* Vehicle fitment parsed from product names is marked UNCONFIRMED.
* Images are the files the old site used; their licence is flagged for owner confirmation.

Safe to run repeatedly: products are matched on their legacy id and existing records are not
overwritten unless --update is passed.
"""
import json
import re
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import Category, Fitment, Product, ProductImage, ProductVariant, unique_slug
from apps.vehicles.models import Generation, Make, VehicleModel

from ..legacy import static_asset

CATEGORY_NAMES = {
    "lighting": "Lighting", "body-kits": "Body Kits & Styling", "wraps": "Decals & Graphics",
    "calipers": "Brake Caliper Painting", "exhaust": "Exhaust Systems",
}

# (pattern in product id, make, model, generation name, chassis code, years, body type)
FITMENT_RULES = [
    (r"c-class-w205", "Mercedes-Benz", "C-Class", "W205", "W205", (2014, 2021), "sedan"),
    (r"ranger-raptor", "Ford", "Ranger", "Raptor (PX)", "", (2018, 2022), "ute"),
    (r"raptor-stripe", "Ford", "Ranger", "Raptor (PX)", "", (2018, 2022), "ute"),
    (r"rgb-drl-headlight", "Ford", "Ranger", "Raptor (PX)", "", (2018, 2022), "ute"),
    (r"hilux-revo", "Toyota", "HiLux", "Revo (AN120/AN130)", "", (2015, None), "ute"),
]
YEAR_RANGE = re.compile(r"(20\d\d)-(20\d\d)")

STARTER_MAKES = ["Toyota", "Ford", "Mercedes-Benz", "BMW", "Audi", "Volkswagen", "Hyundai", "Kia", "Mazda",
                 "Nissan", "Mitsubishi", "Isuzu", "Holden", "Tesla"]


class Command(BaseCommand):
    help = "Import products from the previous static website's data/products.json"

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(Path(settings.BASE_DIR).parent / "data" / "products.json"))
        parser.add_argument("--update", action="store_true", help="Overwrite text/prices of already-imported products")

    @transaction.atomic
    def handle(self, *args, **opts):
        path = Path(opts["file"])
        if not path.exists():
            raise CommandError(f"{path} not found")
        data = json.loads(path.read_text())
        items = data.get("products", [])

        for i, name in enumerate(STARTER_MAKES):
            Make.objects.get_or_create(name=name, defaults={"is_featured": True, "sort_order": i})

        cats = {}
        for i, (slug, name) in enumerate(CATEGORY_NAMES.items()):
            cats[slug], _ = Category.objects.get_or_create(slug=slug, defaults={"name": name, "sort_order": i,
                                                                                 "is_featured": True})
        created = updated = skipped = 0
        for raw in items:
            legacy_id = raw["id"]
            product = Product.objects.filter(legacy_id=legacy_id).first()
            if product and not opts["update"]:
                skipped += 1
                continue
            is_new = product is None
            price = Decimal(str(raw["price"])) if raw.get("price") is not None else None
            sale = Decimal(str(raw["salePrice"])) if raw.get("salePrice") is not None else None
            if is_new:
                product = Product(legacy_id=legacy_id, sku=self._sku(legacy_id))
                product.slug = unique_slug(Product, legacy_id, None, max_length=200)
            product.name = raw["name"][:180]
            product.short_description = (raw.get("summary") or "")[:300]
            product.description = raw.get("description") or ""
            product.category = cats.get(raw.get("category"))
            product.badge = (raw.get("badge") or "")[:30]
            product.is_featured = bool(raw.get("featured"))
            product.price = price
            product.sale_price = sale if (sale is not None and price is not None and sale < price) else None
            if price is None:
                product.purchase_type = Product.QUOTE_ONLY
                product.track_inventory = False
                product.status = Product.PUBLISHED if raw.get("visible", True) else Product.DRAFT
            elif is_new:
                product.purchase_type = Product.INSTALLED if "install" in product.description.lower() else Product.STANDARD
                product.track_inventory = True
                product.status = Product.DRAFT
            product.fits_any_vehicle = "any-car" in legacy_id or "any make" in product.description.lower()
            product.save()

            options = [(v if isinstance(v, str) else v.get("name", ""))[:120] for v in raw.get("variants") or []]
            options = [o for o in options if o]
            if not product.variants.exists():
                if options:
                    for i, name in enumerate(options):
                        ProductVariant.objects.create(product=product, sku=self._sku(f"{product.sku}-{i + 1}"),
                                                      name=name, is_default=(i == 0), sort_order=i)
                else:
                    ProductVariant.objects.create(product=product, sku=product.sku, is_default=True)

            if raw.get("image") and not product.images.exists():
                asset = static_asset(raw["image"], alt=raw.get("imageAlt") or product.name, title=product.name)
                ProductImage.objects.create(product=product, asset=asset, fit=raw.get("imageFit") or "cover",
                                            position=(raw.get("imagePosition") or "")[:30])
            self._fitment(product, legacy_id)
            created += is_new
            updated += not is_new

        self.stdout.write(self.style.SUCCESS(
            f"Legacy catalogue: {created} created, {updated} updated, {skipped} already imported."))
        self.stdout.write("Next: set stock and publish priced products in Dashboard → Products (they are drafts), "
                          "and verify vehicle fitment.")

    def _sku(self, base):
        sku = re.sub(r"[^A-Z0-9]+", "-", base.upper()).strip("-")[:50]
        candidate, n = sku, 2
        while Product.objects.filter(sku=candidate).exists() or ProductVariant.objects.filter(sku=candidate).exists():
            candidate = f"{sku[:46]}-{n}"
            n += 1
        return candidate

    def _fitment(self, product, legacy_id):
        if product.fitments.exists():
            return
        for pattern, make_name, model_name, gen_name, chassis, years, body in FITMENT_RULES:
            if not re.search(pattern, legacy_id):
                continue
            make, _ = Make.objects.get_or_create(name=make_name, defaults={"is_featured": True})
            model, _ = VehicleModel.objects.get_or_create(make=make, name=model_name)
            gen, _ = Generation.objects.get_or_create(
                model=model, name=gen_name,
                defaults={"chassis_code": chassis, "year_start": years[0], "year_end": years[1], "body_type": body})
            yf = yt = None
            m = YEAR_RANGE.search(legacy_id)
            if m:
                yf, yt = int(m.group(1)), int(m.group(2))
            Fitment.objects.create(product=product, make=make, model=model, generation=gen, year_from=yf, year_to=yt,
                                   status=Fitment.UNCONFIRMED,
                                   notes="Imported from previous website — confirm fitment before marking verified.")
            return
