"""Declarative list/edit screens for the simpler dashboard models.

Each Resource names the permission that guards it. The generic views in views_crud.py enforce that
permission on every request; templates only decide what to show.
"""
from dataclasses import dataclass, field

from django import forms

from apps.accounts.models import CustomerTag
from apps.catalog.models import Brand, Category
from apps.commerce.models import Discount, ShippingMethod, ShippingZone
from apps.content.models import (FAQ, Announcement, Article, HomepageSection, NavLink, NewsletterSubscriber, Page,
                                 Redirect, Testimonial)
from apps.services.models import Service
from apps.vehicles.models import Generation, Make, VehicleModel

from .forms import build_form_class


@dataclass
class Resource:
    key: str
    model: type
    perm: str
    label: str
    label_plural: str
    columns: list  # (heading, attribute name or callable)
    group: str
    search: list = field(default_factory=list)
    filters: list = field(default_factory=list)  # model field names with choices / booleans / FKs
    fields: list = None
    exclude: list = field(default_factory=list)
    widgets: dict = field(default_factory=dict)
    help_texts: dict = field(default_factory=dict)
    ordering: list = None
    can_create: bool = True
    can_delete: bool = True
    folder: str = ""
    note: str = ""
    preview: object = None  # callable(obj) -> public URL
    select_related: list = field(default_factory=list)

    def form_class(self):
        return build_form_class(self.model, fields=self.fields, exclude=self.exclude, widgets=self.widgets,
                                help_texts=self.help_texts, folder=self.folder)

    def queryset(self):
        qs = self.model.objects.all()
        if self.select_related:
            qs = qs.select_related(*self.select_related)
        if self.ordering:
            qs = qs.order_by(*self.ordering)
        return qs


def yesno(attr):
    def f(obj):
        return "Yes" if getattr(obj, attr) else "—"
    f.__name__ = attr
    return f


def display(attr):
    def f(obj):
        return getattr(obj, f"get_{attr}_display")()
    return f


CHECKS = forms.CheckboxSelectMultiple
TIMESTAMPS = ["created_at", "updated_at"]

RESOURCES = [
    # ---------------- catalogue
    Resource("categories", Category, "products.edit", "Category", "Categories", group="Catalogue",
             columns=[("Name", "name"), ("Parent", "parent"), ("Featured", yesno("is_featured")),
                      ("Active", yesno("is_active")), ("Order", "sort_order")],
             search=["name"], filters=["is_active", "is_featured"], folder="categories",
             preview=lambda o: o.get_absolute_url()),
    Resource("brands", Brand, "products.edit", "Brand", "Brands", group="Catalogue",
             columns=[("Name", "name"), ("Active", yesno("is_active"))], search=["name"], folder="brands"),
    # ---------------- vehicles
    Resource("makes", Make, "vehicles.edit", "Manufacturer", "Manufacturers", group="Vehicles",
             columns=[("Name", "name"), ("Featured", yesno("is_featured")), ("Active", yesno("is_active")),
                      ("Order", "sort_order")], search=["name"], filters=["is_active", "is_featured"], folder="makes"),
    Resource("vehicle-models", VehicleModel, "vehicles.edit", "Model", "Models", group="Vehicles",
             columns=[("Make", "make"), ("Model", "name"), ("Active", yesno("is_active"))],
             search=["name", "make__name"], filters=["make", "is_active"], select_related=["make"],
             ordering=["make__name", "name"]),
    Resource("generations", Generation, "vehicles.edit", "Generation / variant", "Generations & variants",
             group="Vehicles",
             columns=[("Model", "model"), ("Generation", "name"), ("Chassis", "chassis_code"), ("Series", "series"),
                      ("Years", "years_display"), ("Active", yesno("is_active"))],
             search=["name", "chassis_code", "model__name", "model__make__name"], filters=["is_active"],
             select_related=["model__make"], ordering=["model__make__name", "model__name", "year_start"]),
    # ---------------- services
    Resource("services", Service, "services.edit", "Service", "Services", group="Services",
             columns=[("Title", "title"), ("Starting price", "starting_price"), ("Published", yesno("is_published")),
                      ("Order", "sort_order")], search=["title"], filters=["is_published"], exclude=TIMESTAMPS,
             widgets={"gallery": CHECKS}, folder="services", preview=lambda o: o.get_absolute_url(),
             help_texts={"duration": "Only enter a duration you can reliably meet."}),
    # ---------------- content
    Resource("homepage", HomepageSection, "content.edit", "Homepage section", "Homepage sections", group="Content",
             columns=[("Order", "sort_order"), ("Type", display("kind")), ("Heading", "heading"),
                      ("Visible", yesno("is_visible"))], filters=["kind", "is_visible"], exclude=TIMESTAMPS,
             widgets={"products": CHECKS, "projects": CHECKS}, ordering=["sort_order", "id"], folder="homepage",
             note="Drag order is set by the Order number (lower shows first). Heading text: wrap a word in "
                  "*asterisks* to highlight it in red. Stats and testimonials sections must only contain verified "
                  "facts and permission-confirmed reviews.",
             preview=lambda o: "/"),
    Resource("pages", Page, "content.edit", "Page", "Pages & policies", group="Content",
             columns=[("Title", "title"), ("URL", "get_absolute_url"), ("Status", display("status")),
                      ("Policy", yesno("is_policy")), ("Draft policy", yesno("is_draft_policy"))],
             search=["title", "slug"], filters=["status", "is_policy"], exclude=TIMESTAMPS, folder="pages",
             preview=lambda o: o.get_absolute_url() + "?preview=1",
             note="Policy pages stay marked 'draft policy' until the owner has reviewed them (ideally with legal "
                  "advice). Policies must not limit customers' rights under the Australian Consumer Law."),
    Resource("announcements", Announcement, "content.edit", "Announcement bar", "Announcement bar", group="Content",
             columns=[("Text", "text"), ("Active", yesno("is_active")), ("Starts", "starts_at"), ("Ends", "ends_at")],
             exclude=TIMESTAMPS),
    Resource("faqs", FAQ, "content.edit", "FAQ", "FAQs", group="Content",
             columns=[("Question", "question"), ("Group", "category"), ("Published", yesno("is_published")),
                      ("Order", "sort_order")], search=["question", "answer"], filters=["is_published"],
             exclude=TIMESTAMPS),
    Resource("navigation", NavLink, "content.edit", "Navigation link", "Navigation", group="Content",
             columns=[("Location", display("location")), ("Label", "label"), ("URL", "url"),
                      ("Order", "sort_order"), ("Active", yesno("is_active"))], filters=["location", "is_active"],
             ordering=["location", "sort_order"]),
    Resource("articles", Article, "content.edit", "Article", "News & articles", group="Content",
             columns=[("Title", "title"), ("Status", display("status")), ("Publish at", "publish_at")],
             search=["title", "body"], filters=["status"], exclude=TIMESTAMPS, folder="articles",
             preview=lambda o: o.get_absolute_url() + "?preview=1"),
    Resource("testimonials", Testimonial, "content.edit", "Testimonial", "Testimonials", group="Content",
             columns=[("Customer", "customer_name"), ("Vehicle", "vehicle"), ("Permission", yesno("permission_confirmed")),
                      ("Published", yesno("is_published"))], exclude=TIMESTAMPS,
             note="Only add genuine reviews from real customers, and only publish once you have their permission. "
                  "Testimonials without confirmed permission are never shown on the site."),
    Resource("redirects", Redirect, "content.edit", "Redirect", "Redirects", group="Content",
             columns=[("From", "old_path"), ("To", "new_path"), ("Permanent", yesno("permanent")), ("Hits", "hits")],
             search=["old_path", "new_path"], exclude=["hits"]),
    Resource("subscribers", NewsletterSubscriber, "customers.view", "Subscriber", "Newsletter subscribers",
             group="Customers", columns=[("Email", "email"), ("Active", yesno("is_active")), ("Source", "source"),
                                         ("Joined", "created_at")],
             search=["email"], filters=["is_active"], exclude=TIMESTAMPS, can_create=False),
    Resource("customer-tags", CustomerTag, "customers.edit", "Customer tag", "Customer tags", group="Customers",
             columns=[("Name", "name")]),
    # ---------------- sales
    Resource("discounts", Discount, "discounts.edit", "Discount", "Discounts", group="Sales",
             columns=[("Code", "code"), ("Name", "name"), ("Type", display("kind")), ("Value", "value"),
                      ("Used", "times_used"), ("Active", yesno("is_active")), ("Ends", "ends_at")],
             search=["code", "name"], filters=["is_active", "kind"], exclude=["times_used"] + TIMESTAMPS,
             widgets={"categories": CHECKS}),
    Resource("shipping-zones", ShippingZone, "shipping.edit", "Shipping zone", "Shipping zones", group="Sales",
             columns=[("Name", "name"), ("States", "states"), ("Postcodes", "postcode_ranges"),
                      ("Active", yesno("is_active"))]),
    Resource("shipping-methods", ShippingMethod, "shipping.edit", "Delivery method", "Delivery methods",
             group="Sales",
             columns=[("Name", "name"), ("Type", display("kind")), ("Zone", "zone"), ("Base", "base_rate"),
                      ("Free over", "free_over"), ("Active", yesno("is_active"))], filters=["kind", "is_active"],
             select_related=["zone"],
             note="Only show delivery times you can reliably meet. Oversized items can only use methods that "
                  "allow oversized goods; otherwise customers are directed to request a freight quote."),
]

REGISTRY = {r.key: r for r in RESOURCES}
