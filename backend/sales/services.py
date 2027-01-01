from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from catalog.models import Product, StockMovement
from catalog.services import change_stock
from sales.models import Sale, SaleItem


def _lock_products(product_ids):
    # Siempre en el mismo orden: si una venta bloqueara A y espera B mientras otra
    # bloqueó B y espera A, ninguna podría terminar (interbloqueo).
    products = Product.objects.select_for_update().filter(pk__in=product_ids).order_by("pk")
    return {product.pk: product for product in products}


@transaction.atomic
def create_sale(*, seller, items, customer=None):
    """`items` trae `product_id` y `quantity`. Si un producto no alcanza, no se guarda nada."""
    quantities = {item["product_id"]: item["quantity"] for item in items}
    products = _lock_products(quantities)
    for product_id in quantities:
        if product_id not in products or not products[product_id].is_active:
            raise ValidationError({"items": [f"El producto {product_id} no existe."]})

    total = sum(products[pk].sale_price * quantity for pk, quantity in quantities.items())
    sale = Sale.objects.create(seller=seller, customer=customer, total=total)
    for pk, quantity in quantities.items():
        product = products[pk]
        SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=quantity,
            sale_price=product.sale_price,
            purchase_price=product.purchase_price,
        )
        change_stock(product, -quantity, StockMovement.Reason.SALE, seller, sale=sale)
    return sale


@transaction.atomic
def void_sale(*, sale_id, user):
    # Si llegan dos pedidos juntos, el segundo espera acá y ya no la encuentra completada.
    sale = get_object_or_404(
        Sale.objects.select_for_update(), pk=sale_id, status=Sale.Status.COMPLETED
    )
    sale.status = Sale.Status.VOIDED
    sale.voided_at = timezone.now()
    sale.voided_by = user
    sale.save(update_fields=["status", "voided_at", "voided_by"])

    quantities = dict(sale.items.values_list("product_id", "quantity"))
    for pk, product in _lock_products(quantities).items():
        change_stock(product, quantities[pk], StockMovement.Reason.VOID, user, sale=sale)
