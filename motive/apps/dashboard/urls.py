from django.urls import path

from . import views_crud, views_home, views_ops, views_orders, views_products

app_name = "dashboard"

urlpatterns = [
    path("", views_home.home, name="home"),
    path("analytics/", views_home.analytics, name="analytics"),

    path("orders/", views_orders.orders, name="orders"),
    path("orders/<int:pk>/", views_orders.order_detail, name="order"),
    path("orders/<int:pk>/status/", views_orders.order_status, name="order_status"),
    path("orders/<int:pk>/note/", views_orders.order_note, name="order_note"),
    path("orders/<int:pk>/shipment/", views_orders.order_shipment, name="order_shipment"),
    path("orders/<int:pk>/refund/", views_orders.order_refund, name="order_refund"),
    path("orders/<int:pk>/<str:kind>/", views_orders.order_document, name="order_document"),
    path("payments/", views_orders.payments, name="payments"),

    path("products/", views_products.products, name="products"),
    path("products/new/", views_products.product_edit, name="product_new"),
    path("products/bulk/", views_products.products_bulk, name="products_bulk"),
    path("products/import/", views_products.products_import, name="products_import"),
    path("products/<int:pk>/", views_products.product_edit, name="product_edit"),
    path("products/<int:pk>/duplicate/", views_products.product_duplicate, name="product_duplicate"),
    path("products/<int:pk>/archive/", views_products.product_archive, name="product_archive"),
    path("reviews/", views_ops.reviews, name="reviews"),

    path("inventory/", views_ops.inventory_list, name="inventory"),
    path("inventory/<int:pk>/adjust/", views_ops.inventory_adjust, name="inventory_adjust"),

    path("customers/", views_ops.customers, name="customers"),
    path("customers/<int:pk>/", views_ops.customer_detail, name="customer"),

    path("enquiries/", views_ops.enquiries, name="enquiries"),
    path("enquiries/<int:pk>/", views_ops.enquiry_detail, name="enquiry"),
    path("enquiries/<int:pk>/quote/", views_ops.enquiry_quote, name="enquiry_quote"),
    path("enquiries/photo/<int:pk>/", views_ops.enquiry_attachment, name="enquiry_attachment"),
    path("quotes/", views_ops.quotes, name="quotes"),
    path("quotes/new/", views_ops.quote_detail, name="quote_new"),
    path("quotes/<int:pk>/", views_ops.quote_detail, name="quote"),

    path("builds/", views_ops.projects, name="projects"),
    path("builds/new/", views_ops.project_edit, name="project_new"),
    path("builds/<int:pk>/", views_ops.project_edit, name="project_edit"),

    path("media/", views_ops.media, name="media"),
    path("media/<int:pk>/", views_ops.media_detail, name="media_detail"),

    path("staff/", views_ops.staff, name="staff"),
    path("staff/new/", views_ops.staff_edit, name="staff_new"),
    path("staff/<int:pk>/", views_ops.staff_edit, name="staff_edit"),
    path("settings/", views_ops.business_settings, name="settings"),
    path("audit/", views_ops.audit_log, name="audit"),
    path("emails/", views_ops.email_log, name="emails"),

    path("manage/<slug:key>/", views_crud.resource_list, name="resource_list"),
    path("manage/<slug:key>/new/", views_crud.resource_edit, name="resource_new"),
    path("manage/<slug:key>/<int:pk>/", views_crud.resource_edit, name="resource_edit"),
    path("manage/<slug:key>/<int:pk>/delete/", views_crud.resource_delete, name="resource_delete"),
]
