from django.conf import settings
from django.db import models
from django.db.models import Q

from catalog.models import Product


class Customer(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "customer"
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class Sale(models.Model):
    class Status(models.TextChoices):
        COMPLETED = "completed", "Completada"
        VOIDED = "voided", "Eliminada"

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales"
    )
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, null=True, blank=True, related_name="sales"
    )
    status = models.CharField(max_length=10, choices=Status, default=Status.COMPLETED)
    total = models.DecimalField(max_digits=20, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        db_table = "sale"
        ordering = ["-id"]
        constraints = [
            # Una venta eliminada dice siempre cuándo y quién; una completada, nunca.
            models.CheckConstraint(
                condition=Q(status="completed", voided_at=None, voided_by=None)
                | Q(status="voided", voided_at__isnull=False, voided_by__isnull=False),
                name="sale_status_consistent",
            ),
            models.CheckConstraint(condition=Q(total__gte=0), name="sale_total_not_negative"),
        ]

    @property
    def profit(self):
        return sum(item.profit for item in self.items.all())


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.PROTECT, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="sale_items")
    quantity = models.IntegerField()
    # Copias del momento de la venta: cambiar el producto no altera ventas viejas.
    sale_price = models.DecimalField(max_digits=12, decimal_places=2)
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "sale_item"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["sale", "product"], name="sale_item_product_unique"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="sale_item_quantity_positive"),
            models.CheckConstraint(
                condition=Q(sale_price__gte=0, purchase_price__gte=0),
                name="sale_item_prices_not_negative",
            ),
        ]

    @property
    def profit(self):
        return (self.sale_price - self.purchase_price) * self.quantity
