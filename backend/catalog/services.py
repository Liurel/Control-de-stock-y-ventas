"""Único lugar donde cambia el stock. Cada cambio guarda su movimiento en la misma transacción."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import APIException

from catalog.models import Product, StockEntry, StockMovement

Reason = StockMovement.Reason


class InsufficientStock(APIException):
    status_code = 409
    default_code = "insufficient_stock"
    default_detail = "No hay stock suficiente."


def _lock_product(product_id):
    # La fila queda bloqueada hasta el final de la transacción: otro cambio sobre el
    # mismo producto espera y después lee el stock ya actualizado.
    return get_object_or_404(Product.objects.select_for_update(), pk=product_id, is_active=True)


def change_stock(product, quantity, reason, user, note="", entry=None, sale=None):
    """El producto tiene que venir bloqueado, salvo que se acabe de crear."""
    if product.stock + quantity < 0:
        raise InsufficientStock(
            f"No hay stock suficiente de {product.name}: quedan {product.stock}."
        )
    product.stock += quantity
    product.save(update_fields=["stock"])
    StockMovement.objects.create(
        product=product,
        quantity=quantity,
        reason=reason,
        note=note,
        entry=entry,
        sale=sale,
        user=user,
    )


@transaction.atomic
def create_product(*, user, tags=(), stock=0, **fields):
    product = Product.objects.create(**fields)
    product.tags.set(tags)
    if stock:
        change_stock(product, stock, Reason.INITIAL, user)
    return product


@transaction.atomic
def update_product(product, *, tags=None, **fields):
    for name, value in fields.items():
        setattr(product, name, value)
    # Solo los campos editados: guardar la fila entera pisaría una venta simultánea.
    product.save(update_fields=list(fields))
    if tags is not None:
        product.tags.set(tags)
    return product


def set_product_active(product, is_active):
    product.is_active = is_active
    product.save(update_fields=["is_active"])
    return product


@transaction.atomic
def register_entry(*, product_id, quantity, purchase_price, user):
    product = _lock_product(product_id)
    entry = StockEntry.objects.create(
        product=product, quantity=quantity, purchase_price=purchase_price, user=user
    )
    product.purchase_price = purchase_price
    product.save(update_fields=["purchase_price"])
    change_stock(product, quantity, Reason.ENTRY, user, entry=entry)
    return product


@transaction.atomic
def adjust_stock(*, product_id, reason, quantity, user, note=""):
    """En una rotura o pérdida, `quantity` es lo que se resta; en un conteo, lo contado."""
    product = _lock_product(product_id)
    change = quantity - product.stock if reason == Reason.COUNT else -quantity
    if change:  # Un conteo que coincide no cambia el stock ni deja movimiento.
        change_stock(product, change, reason, user, note=note)
    return product
