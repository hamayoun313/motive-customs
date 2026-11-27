from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView
from rest_framework.routers import DefaultRouter

from . import views
from .permissions import IsStaff

router = DefaultRouter()
router.register("categories", views.CategoryViewSet, basename="category")
router.register("vehicles/makes", views.MakeViewSet, basename="make")
router.register("products", views.ProductViewSet, basename="product")
router.register("staff/orders", views.StaffOrderViewSet, basename="staff-order")
router.register("staff/enquiries", views.StaffEnquiryViewSet, basename="staff-enquiry")
router.register("staff/inventory", views.StaffInventoryViewSet, basename="staff-inventory")

app_name = "api"

urlpatterns = [
    path("me/orders/", views.MyOrdersView.as_view(), name="my-orders"),
    path("schema/", SpectacularAPIView.as_view(permission_classes=[IsStaff]), name="schema"),
    path("docs/", SpectacularRedocView.as_view(url_name="api:schema", permission_classes=[IsStaff]), name="docs"),
    path("", include(router.urls)),
]
