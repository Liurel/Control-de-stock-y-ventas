from decimal import Decimal

import pytest
from django.db.models import Sum
from django.test import Client

from accounts.models import User
from catalog import services

PASSWORD = "clave-ficticia-2026"


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """El hash real es lento a propósito; en las pruebas solo demora."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def owner(db):
    return User.objects.create_superuser("duena@example.com", "Dueña", PASSWORD)


@pytest.fixture
def seller(db):
    return User.objects.create_user("vendedor@example.com", "Vendedor", PASSWORD, "seller")


@pytest.fixture
def owner_client(owner):
    client = Client()
    client.force_login(owner)
    return client


@pytest.fixture
def seller_client(seller):
    client = Client()
    client.force_login(seller)
    return client


@pytest.fixture
def product(owner):
    return services.create_product(
        user=owner,
        name="Sábana",
        purchase_price=Decimal("200"),
        sale_price=Decimal("250"),
        stock=10,
        min_stock=2,
    )


def assert_movements_match_stock(product):
    product.refresh_from_db()
    total = product.movements.aggregate(total=Sum("quantity"))["total"] or 0
    assert total == product.stock
