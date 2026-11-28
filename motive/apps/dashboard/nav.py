from django.urls import reverse

from apps.core.permissions import user_permissions

# (group, [(label, url name, args, permission, nav key)])
NAV = [
    ("", [("Overview", "dashboard:home", [], "dashboard.view", "home")]),
    ("Sales", [
        ("Orders", "dashboard:orders", [], "orders.view", "orders"),
        ("Payments", "dashboard:payments", [], "payments.view", "payments"),
        ("Discounts", "dashboard:resource_list", ["discounts"], "discounts.edit", "discounts"),
        ("Delivery methods", "dashboard:resource_list", ["shipping-methods"], "shipping.edit", "shipping-methods"),
        ("Shipping zones", "dashboard:resource_list", ["shipping-zones"], "shipping.edit", "shipping-zones"),
    ]),
    ("Leads", [
        ("Enquiries", "dashboard:enquiries", [], "quotes.view", "enquiries"),
        ("Quotes", "dashboard:quotes", [], "quotes.view", "quotes"),
    ]),
    ("Catalogue", [
        ("Products", "dashboard:products", [], "products.view", "products"),
        ("Reviews", "dashboard:reviews", [], "products.view", "reviews"),
        ("Inventory", "dashboard:inventory", [], "inventory.view", "inventory"),
        ("Categories", "dashboard:resource_list", ["categories"], "products.edit", "categories"),
        ("Brands", "dashboard:resource_list", ["brands"], "products.edit", "brands"),
    ]),
    ("Vehicles", [
        ("Manufacturers", "dashboard:resource_list", ["makes"], "vehicles.edit", "makes"),
        ("Models", "dashboard:resource_list", ["vehicle-models"], "vehicles.edit", "vehicle-models"),
        ("Generations", "dashboard:resource_list", ["generations"], "vehicles.edit", "generations"),
    ]),
    ("Customers", [
        ("Customers", "dashboard:customers", [], "customers.view", "customers"),
        ("Subscribers", "dashboard:resource_list", ["subscribers"], "customers.view", "subscribers"),
        ("Customer tags", "dashboard:resource_list", ["customer-tags"], "customers.edit", "customer-tags"),
    ]),
    ("Content", [
        ("Homepage", "dashboard:resource_list", ["homepage"], "content.edit", "homepage"),
        ("Services", "dashboard:resource_list", ["services"], "services.edit", "services"),
        ("Builds gallery", "dashboard:projects", [], "gallery.edit", "projects"),
        ("Pages & policies", "dashboard:resource_list", ["pages"], "content.edit", "pages"),
        ("News", "dashboard:resource_list", ["articles"], "content.edit", "articles"),
        ("FAQs", "dashboard:resource_list", ["faqs"], "content.edit", "faqs"),
        ("Testimonials", "dashboard:resource_list", ["testimonials"], "content.edit", "testimonials"),
        ("Announcement bar", "dashboard:resource_list", ["announcements"], "content.edit", "announcements"),
        ("Navigation", "dashboard:resource_list", ["navigation"], "content.edit", "navigation"),
        ("Redirects", "dashboard:resource_list", ["redirects"], "content.edit", "redirects"),
        ("Media library", "dashboard:media", [], "media.edit", "media"),
    ]),
    ("Business", [
        ("Analytics", "dashboard:analytics", [], "analytics.view", "analytics"),
        ("Emails sent", "dashboard:emails", [], "settings.edit", "emails"),
        ("Staff", "dashboard:staff", [], "staff.manage", "staff"),
        ("Settings", "dashboard:settings", [], "settings.edit", "settings"),
        ("Audit log", "dashboard:audit", [], "audit.view", "audit"),
    ]),
]


def nav_for(user):
    perms = user_permissions(user)
    out = []
    for group, items in NAV:
        links = [{"label": label, "url": reverse(name, args=args), "key": key}
                 for label, name, args, perm, key in items if perm in perms]
        if links:
            out.append({"group": group, "links": links})
    return out
