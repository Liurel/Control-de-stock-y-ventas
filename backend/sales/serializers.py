from rest_framework import serializers

from catalog.serializers import MAX_QUANTITY
from sales.models import Customer, Sale, SaleItem


class SellerCustomerSerializer(serializers.ModelSerializer):
    """Lo justo para elegir un cliente al vender, sin dirección ni historial."""

    class Meta:
        model = Customer
        fields = ["id", "name", "phone"]


class OwnerCustomerSerializer(serializers.ModelSerializer):
    purchase_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Customer
        fields = ["id", "name", "phone", "address", "is_active", "purchase_count"]


class CustomerWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["name", "phone", "address"]


class CustomerFilterSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True)
    deleted = serializers.BooleanField(required=False)


class CustomerProductSerializer(serializers.Serializer):
    product = serializers.IntegerField(source="product_id")
    name = serializers.CharField(source="product__name")
    quantity = serializers.IntegerField(source="total_quantity")


class SellerSaleItemSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="product.name")

    class Meta:
        model = SaleItem
        fields = ["product", "name", "quantity", "sale_price"]


class OwnerSaleItemSerializer(SellerSaleItemSerializer):
    class Meta(SellerSaleItemSerializer.Meta):
        fields = SellerSaleItemSerializer.Meta.fields + ["purchase_price"]


class SellerSaleSerializer(serializers.ModelSerializer):
    """Comprobante que recibe `seller` al vender. No agregar costos ni ganancias."""

    customer = SellerCustomerSerializer()
    items = SellerSaleItemSerializer(many=True)

    class Meta:
        model = Sale
        fields = ["id", "customer", "items", "total", "created_at"]


class OwnerSaleSerializer(SellerSaleSerializer):
    seller = serializers.CharField(source="seller.name")
    items = OwnerSaleItemSerializer(many=True)
    profit = serializers.DecimalField(max_digits=20, decimal_places=2)

    class Meta(SellerSaleSerializer.Meta):
        fields = SellerSaleSerializer.Meta.fields + ["seller", "profit"]


class SaleItemWriteSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY)


class SaleWriteSerializer(serializers.Serializer):
    """Precios y total no se reciben: los pone el servidor."""

    customer = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.filter(is_active=True), required=False, allow_null=True
    )
    items = SaleItemWriteSerializer(many=True, allow_empty=False, max_length=100)

    def validate_items(self, items):
        if len({item["product_id"] for item in items}) < len(items):
            raise serializers.ValidationError("Hay un producto repetido: sumá las cantidades.")
        return items


class SaleFilterSerializer(serializers.Serializer):
    customer = serializers.IntegerField(required=False)
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)
