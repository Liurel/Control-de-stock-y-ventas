from rest_framework import serializers

from catalog.models import Product, StockMovement, Tag

MAX_QUANTITY = 1_000_000


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "type", "name"]

    def validate(self, data):
        type_ = data.get("type", getattr(self.instance, "type", None))
        name = data.get("name", getattr(self.instance, "name", None))
        same = Tag.objects.filter(type=type_, name__iexact=name)
        if self.instance:
            same = same.exclude(pk=self.instance.pk)
        if same.exists():
            raise serializers.ValidationError({"name": ["Ya existe esa etiqueta."]})
        return data


class SellerProductSerializer(serializers.ModelSerializer):
    """Lo que ve `seller`. No agregar acá costos, ganancias ni nada que permita deducirlos."""

    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ["id", "sku", "name", "tags", "sale_price", "stock", "min_stock", "needs_restock"]


class OwnerProductSerializer(SellerProductSerializer):
    profit = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    profit_percent = serializers.DecimalField(max_digits=None, decimal_places=1, read_only=True)
    warnings = serializers.SerializerMethodField()

    class Meta(SellerProductSerializer.Meta):
        fields = SellerProductSerializer.Meta.fields + [
            "purchase_price",
            "profit",
            "profit_percent",
            "is_active",
            "warnings",
        ]

    def get_warnings(self, product):
        if product.sale_price < product.purchase_price:
            message = "El precio de venta es menor que el de compra."
            return [{"code": "sale_below_cost", "message": message}]
        return []


class ProductCreateSerializer(serializers.ModelSerializer):
    stock = serializers.IntegerField(min_value=0, max_value=MAX_QUANTITY, default=0)

    class Meta:
        model = Product
        fields = ["sku", "name", "tags", "purchase_price", "sale_price", "stock", "min_stock"]

    def validate_sku(self, value):
        return value or None  # Varios productos pueden no tener código.


class ProductUpdateSerializer(ProductCreateSerializer):
    stock = None

    class Meta(ProductCreateSerializer.Meta):
        fields = ["sku", "name", "tags", "sale_price", "min_stock"]

    def validate(self, data):
        messages = {
            "stock": "El stock se cambia con un ingreso o un ajuste.",
            "purchase_price": "El precio de compra se cambia con un ingreso.",
        }
        errors = {name: [text] for name, text in messages.items() if name in self.initial_data}
        if errors:
            raise serializers.ValidationError(errors)
        return data


class ProductFilterSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True)
    tag = serializers.ListField(child=serializers.IntegerField(), required=False)
    restock = serializers.BooleanField(required=False)
    deleted = serializers.BooleanField(required=False)


class EntrySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY)
    purchase_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)


class AdjustmentSerializer(serializers.Serializer):
    reason = serializers.ChoiceField(choices=["damage", "loss", "count"])
    quantity = serializers.IntegerField(min_value=0, max_value=MAX_QUANTITY)
    note = serializers.CharField(max_length=200, required=False, allow_blank=True)

    def validate(self, data):
        if data["reason"] != "count" and data["quantity"] == 0:
            raise serializers.ValidationError({"quantity": ["Tiene que ser mayor que cero."]})
        return data


class MovementSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.name")
    purchase_price = serializers.DecimalField(
        source="entry.purchase_price", max_digits=12, decimal_places=2, default=None
    )

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "quantity",
            "reason",
            "note",
            "purchase_price",
            "sale",
            "user",
            "created_at",
        ]
