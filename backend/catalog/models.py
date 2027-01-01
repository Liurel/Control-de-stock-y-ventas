from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class Tag(models.Model):
    class Type(models.TextChoices):
        PRODUCT_TYPE = "product_type", "Tipo de producto"
        FEATURE = "feature", "Característica"
        COLOR = "color", "Color"

    type = models.CharField(max_length=20, choices=Type)
    name = models.CharField(max_length=60)

    class Meta:
        db_table = "tag"
        ordering = ["type", "name"]
        constraints = [
            # Sin distinguir mayúsculas: "Azul" y "azul" son la misma etiqueta.
            models.UniqueConstraint("type", Lower("name"), name="tag_type_name_unique"),
            models.CheckConstraint(
                condition=Q(type__in=["product_type", "feature", "color"]), name="tag_type_valid"
            ),
        ]

    def __str__(self):
        return self.name


class Product(models.Model):
    sku = models.CharField(max_length=40, unique=True, null=True, blank=True)
    name = models.CharField(max_length=150)
    tags = models.ManyToManyField(Tag, related_name="products", blank=True)
    purchase_price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    sale_price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    stock = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    min_stock = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "product"
        ordering = ["name", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(stock__gte=0), name="product_stock_not_negative"),
            models.CheckConstraint(
                condition=Q(min_stock__gte=0), name="product_min_stock_not_negative"
            ),
            models.CheckConstraint(
                condition=Q(purchase_price__gte=0), name="product_purchase_price_not_negative"
            ),
            models.CheckConstraint(
                condition=Q(sale_price__gte=0), name="product_sale_price_not_negative"
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def profit(self):
        return self.sale_price - self.purchase_price

    @property
    def profit_percent(self):
        """Ganancia sobre el precio de compra. Sin costo no hay porcentaje posible."""
        if not self.purchase_price:
            return None
        percent = self.profit * 100 / self.purchase_price
        return percent.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    @property
    def needs_restock(self):
        return self.stock <= self.min_stock


class StockEntry(models.Model):
    """Ingreso de mercadería."""

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="entries")
    quantity = models.IntegerField()
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stock_entry"
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="stock_entry_quantity_positive"
            ),
            models.CheckConstraint(
                condition=Q(purchase_price__gte=0), name="stock_entry_price_not_negative"
            ),
        ]


class StockMovement(models.Model):
    """Historial del stock: la suma de los movimientos da siempre `product.stock`."""

    class Reason(models.TextChoices):
        INITIAL = "initial", "Stock inicial"
        ENTRY = "entry", "Ingreso"
        DAMAGE = "damage", "Rotura"
        LOSS = "loss", "Pérdida"
        COUNT = "count", "Conteo"
        SALE = "sale", "Venta"
        VOID = "void", "Venta eliminada"

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")
    quantity = models.IntegerField()
    reason = models.CharField(max_length=10, choices=Reason)
    note = models.CharField(max_length=200, blank=True)
    entry = models.OneToOneField(StockEntry, on_delete=models.PROTECT, null=True, blank=True)
    sale = models.ForeignKey(
        "sales.Sale", on_delete=models.PROTECT, null=True, blank=True, related_name="movements"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stock_movement"
        ordering = ["-id"]
        constraints = [
            models.CheckConstraint(condition=~Q(quantity=0), name="stock_movement_not_zero"),
            models.CheckConstraint(
                condition=Q(
                    reason__in=["initial", "entry", "damage", "loss", "count", "sale", "void"]
                ),
                name="stock_movement_reason_valid",
            ),
        ]
