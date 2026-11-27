from rest_framework import serializers

from apps.catalog.models import Category, Fitment, Product, ProductVariant
from apps.commerce.models import Order, OrderItem
from apps.services.models import Enquiry
from apps.vehicles.models import Generation, Make, VehicleModel


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "parent", "description"]


class GenerationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Generation
        fields = ["id", "name", "chassis_code", "series", "body_type", "trim", "year_start", "year_end"]


class VehicleModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleModel
        fields = ["id", "name", "slug"]


class MakeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Make
        fields = ["id", "name", "slug", "is_featured"]


class VariantSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(source="unit_price", max_digits=10, decimal_places=2, read_only=True)
    regular_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = ["id", "sku", "name", "price", "regular_price", "in_stock"]

    def get_in_stock(self, v) -> bool:
        return v.can_fulfil(1)


class FitmentSerializer(serializers.ModelSerializer):
    make = serializers.CharField(source="make.name")
    model = serializers.CharField(source="model.name", default=None)
    generation = serializers.CharField(source="generation.name", default=None)

    class Meta:
        model = Fitment
        fields = ["make", "model", "generation", "year_from", "year_to", "notes", "status"]


class ProductListSerializer(serializers.ModelSerializer):
    url = serializers.CharField(source="get_absolute_url", read_only=True)
    category = serializers.CharField(source="category.name", default=None)
    price = serializers.DecimalField(source="current_price", max_digits=10, decimal_places=2, read_only=True)
    regular_price = serializers.DecimalField(source="price", max_digits=10, decimal_places=2, read_only=True)
    image = serializers.SerializerMethodField()
    on_sale = serializers.BooleanField(read_only=True)
    availability = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "slug", "sku", "url", "short_description", "category", "price", "regular_price",
                  "on_sale", "availability", "purchase_type", "badge", "image"]

    def get_image(self, p) -> str | None:
        img = p.primary_image
        return img.asset.url if img and img.asset else None


class ProductDetailSerializer(ProductListSerializer):
    variants = serializers.SerializerMethodField()
    fitments = FitmentSerializer(many=True, read_only=True)
    images = serializers.SerializerMethodField()
    specs = serializers.SerializerMethodField()
    requires_fitment_confirmation = serializers.BooleanField(read_only=True)

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "description", "brand", "material", "colour", "finish", "lead_time", "fits_any_vehicle",
            "requires_fitment_confirmation", "warranty_info", "installation_info", "shipping_info",
            "variants", "fitments", "images", "specs"]

    def get_variants(self, p) -> list[dict]:
        return VariantSerializer(p.active_variants, many=True).data

    def get_images(self, p) -> list[dict]:
        return [{"url": i.asset.url, "alt": i.asset.alt_text or p.name} for i in p.images.all() if i.asset]

    def get_specs(self, p) -> list[dict]:
        return [{"label": s.label, "value": s.value} for s in p.specs.all()]


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["product_name", "variant_name", "sku", "unit_price", "quantity", "line_total"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    payment_status_label = serializers.CharField(source="get_payment_status_display", read_only=True)

    class Meta:
        model = Order
        fields = ["number", "placed_at", "status", "status_label", "payment_status", "payment_status_label",
                  "fulfilment_method", "subtotal", "discount_total", "shipping_total", "tax_total", "total",
                  "refunded_total", "items"]


class StaffOrderSerializer(OrderSerializer):
    class Meta(OrderSerializer.Meta):
        fields = OrderSerializer.Meta.fields + ["id", "email", "first_name", "last_name", "phone"]


class EnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = Enquiry
        fields = ["id", "reference", "kind", "status", "name", "email", "phone", "vehicle_make", "vehicle_model",
                  "vehicle_year", "service_label", "budget", "message", "created_at", "assigned_to", "scheduled_for"]


class InventorySerializer(serializers.ModelSerializer):
    product = serializers.CharField(source="product.name")
    available = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProductVariant
        fields = ["id", "sku", "product", "name", "stock_on_hand", "stock_reserved", "available",
                  "low_stock_threshold", "allow_backorder"]
