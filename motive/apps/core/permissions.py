"""Role-based access control.

Every staff capability is a permission code. Roles map to sets of codes. Views and
API endpoints check codes on the server, so hiding a button is never the only guard.
"""

OWNER = "owner"
ADMINISTRATOR = "administrator"
SALES_MANAGER = "sales_manager"
INVENTORY_MANAGER = "inventory_manager"
CONTENT_EDITOR = "content_editor"
FULFILMENT = "fulfilment"
SUPPORT = "support"
CUSTOMER = "customer"

ROLE_CHOICES = [
    (CUSTOMER, "Customer"),
    (OWNER, "Owner"),
    (ADMINISTRATOR, "Administrator"),
    (SALES_MANAGER, "Sales manager"),
    (INVENTORY_MANAGER, "Inventory manager"),
    (CONTENT_EDITOR, "Content editor"),
    (FULFILMENT, "Fulfilment staff"),
    (SUPPORT, "Customer support"),
]
STAFF_ROLES = {r for r, _ in ROLE_CHOICES if r != CUSTOMER}

PERMISSIONS = {
    "dashboard.view": "View the dashboard overview",
    "products.view": "View products",
    "products.edit": "Create and edit products, categories, brands",
    "products.view_cost": "See product cost prices",
    "vehicles.edit": "Manage vehicles and fitment",
    "inventory.view": "View inventory",
    "inventory.adjust": "Adjust stock levels",
    "orders.view": "View orders",
    "orders.fulfil": "Update fulfilment, tracking and notes",
    "orders.export": "Export order records",
    "payments.view": "View payments",
    "payments.refund": "Issue refunds",
    "customers.view": "View customer profiles",
    "customers.edit": "Edit customer notes and tags",
    "quotes.view": "View enquiries and quotes",
    "quotes.edit": "Respond to enquiries and prepare quotes",
    "services.edit": "Manage services",
    "gallery.edit": "Manage completed projects",
    "content.edit": "Manage pages, homepage, banners, FAQs, navigation",
    "media.edit": "Upload and manage media",
    "discounts.edit": "Manage discounts",
    "shipping.edit": "Manage shipping rules",
    "analytics.view": "View analytics and reports",
    "staff.manage": "Manage staff accounts and roles",
    "settings.edit": "Edit business settings",
    "audit.view": "View the audit log",
}

_ALL = set(PERMISSIONS)

ROLE_PERMISSIONS = {
    OWNER: _ALL,
    ADMINISTRATOR: _ALL - {"staff.manage"},
    SALES_MANAGER: {
        "dashboard.view", "products.view", "orders.view", "orders.fulfil", "orders.export",
        "payments.view", "customers.view", "customers.edit", "quotes.view", "quotes.edit",
        "discounts.edit", "analytics.view", "inventory.view",
    },
    INVENTORY_MANAGER: {
        "dashboard.view", "products.view", "products.edit", "products.view_cost", "vehicles.edit",
        "inventory.view", "inventory.adjust", "orders.view", "media.edit",
    },
    CONTENT_EDITOR: {
        "dashboard.view", "products.view", "content.edit", "media.edit", "gallery.edit", "services.edit",
    },
    FULFILMENT: {"dashboard.view", "orders.view", "orders.fulfil", "inventory.view", "products.view"},
    SUPPORT: {
        "dashboard.view", "orders.view", "customers.view", "customers.edit", "quotes.view", "quotes.edit",
        "products.view",
    },
    CUSTOMER: set(),
}


def user_permissions(user):
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return set()
    if user.is_superuser:
        return set(_ALL)
    return set(ROLE_PERMISSIONS.get(getattr(user, "role", CUSTOMER), set()))


def has_perm(user, code):
    if code not in PERMISSIONS:
        raise ValueError(f"Unknown permission code {code}")
    return code in user_permissions(user)


def is_staff_member(user):
    return bool(getattr(user, "is_authenticated", False) and user.is_active and
                (user.is_superuser or getattr(user, "role", CUSTOMER) in STAFF_ROLES))
