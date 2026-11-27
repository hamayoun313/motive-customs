from django.db.models import Prefetch
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.catalog.models import Category, Fitment, Product, ProductVariant
from apps.catalog.search import search_products
from apps.commerce.models import Order
from apps.services.models import Enquiry
from apps.vehicles.models import Generation, Make, VehicleModel

from . import serializers as s
from .permissions import StaffPermission

PRODUCT_FILTERS = [
    OpenApiParameter(name, str, description=desc) for name, desc in [
        ("q", "Search text (name, SKU, description, vehicle)"),
        ("category", "Category slug"), ("brand", "Brand slug"),
        ("make", "Vehicle make slug"), ("model", "Vehicle model slug"), ("gen", "Generation id"),
        ("year", "Vehicle year"), ("availability", "in_stock | buy_online | quote"),
        ("min_price", "Minimum price (AUD)"), ("max_price", "Maximum price (AUD)"),
        ("sort", "featured | relevance | newest | price_asc | price_desc | name"),
    ]
]


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True).order_by("sort_order", "name")
    serializer_class = s.CategorySerializer
    lookup_field = "slug"
    pagination_class = None


class MakeViewSet(viewsets.ReadOnlyModelViewSet):
    """Vehicle makes, with nested models and generations for the vehicle selector."""
    queryset = Make.objects.filter(is_active=True)
    serializer_class = s.MakeSerializer
    lookup_field = "slug"
    pagination_class = None

    @extend_schema(responses=s.VehicleModelSerializer(many=True))
    @action(detail=True)
    def models(self, request, slug=None):
        make = self.get_object()
        qs = VehicleModel.objects.filter(make=make, is_active=True)
        return Response(s.VehicleModelSerializer(qs, many=True).data)

    @extend_schema(responses=s.GenerationSerializer(many=True),
                   parameters=[OpenApiParameter("model", str, required=True, description="Model slug")])
    @action(detail=True)
    def generations(self, request, slug=None):
        make = self.get_object()
        qs = Generation.objects.filter(model__make=make, model__slug=request.query_params.get("model", ""),
                                       is_active=True)
        return Response(s.GenerationSerializer(qs, many=True).data)


@extend_schema(parameters=PRODUCT_FILTERS)
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Published products. Prices are always calculated server-side."""
    lookup_field = "slug"
    filter_backends = []

    def get_queryset(self):
        if self.action == "retrieve":
            return Product.objects.published().with_listing_data().prefetch_related(
                "specs", Prefetch("fitments", queryset=Fitment.objects.select_related("make", "model", "generation")))
        qs, _ = search_products(self.request.query_params)
        return qs

    def get_serializer_class(self):
        return s.ProductDetailSerializer if self.action == "retrieve" else s.ProductListSerializer


class MyOrdersView(generics.ListAPIView):
    """The signed-in customer's own orders."""
    serializer_class = s.OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = []

    def get_queryset(self):
        return (Order.objects.filter(user=self.request.user).exclude(payment_status=Order.PAY_EXPIRED)
                .prefetch_related("items").order_by("-placed_at"))


class StaffOrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.StaffOrderSerializer
    permission_classes = [StaffPermission]
    required_perm = "orders.view"
    filterset_fields = ["status", "payment_status", "fulfilment_method"]
    ordering_fields = ["placed_at", "total"]

    def get_queryset(self):
        return Order.objects.prefetch_related("items").order_by("-placed_at")


class StaffEnquiryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.EnquirySerializer
    permission_classes = [StaffPermission]
    required_perm = "quotes.view"
    filterset_fields = ["status", "kind"]
    ordering_fields = ["created_at"]
    queryset = Enquiry.objects.order_by("-created_at")


class StaffInventoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.InventorySerializer
    permission_classes = [StaffPermission]
    required_perm = "inventory.view"
    filterset_fields = ["product", "allow_backorder"]
    queryset = ProductVariant.objects.select_related("product").filter(product__track_inventory=True) \
        .order_by("product__name", "sort_order")
