from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from decimal import Decimal

import pytest
from conftest import assert_movements_match_stock
from django.db import IntegrityError, connection, transaction

from catalog import services as catalog
from catalog.services import InsufficientStock
from sales.models import Customer, Sale
from sales.services import create_sale, void_sale

pytestmark = pytest.mark.django_db

JSON = {"content_type": "application/json"}


@pytest.fixture
def towel(owner):
    return catalog.create_product(
        user=owner, name="Toalla", purchase_price=Decimal("80"), sale_price=Decimal("100"), stock=1
    )


@pytest.fixture
def customer():
    return Customer.objects.create(name="Ana Ficticia", phone="000-0001", address="Calle Falsa 1")


def sell(client, *items, **extra):
    data = {"items": [{"product_id": p.id, "quantity": q} for p, q in items]} | extra
    return client.post("/api/sales/", data, **JSON)


def run_in_thread(pool, function, **kwargs):
    def call():
        try:
            return function(**kwargs)
        finally:
            connection.close()

    return pool.submit(call)


# Ventas


def test_sale_with_several_products_and_customer(owner_client, product, towel, customer):
    response = sell(owner_client, (product, 2), (towel, 1), customer=customer.id)
    assert response.status_code == 201
    body = response.json()
    assert (body["total"], body["profit"]) == ("600.00", "120.00")
    assert body["customer"]["name"] == "Ana Ficticia"
    assert [i["quantity"] for i in body["items"]] == [2, 1]
    for item, stock in ((product, 8), (towel, 0)):
        assert_movements_match_stock(item)
        assert item.stock == stock
        assert item.movements.first().reason == "sale"


def test_prices_sent_by_the_browser_are_ignored(seller_client, product):
    data = {"items": [{"product_id": product.id, "quantity": 1, "sale_price": "1"}], "total": "1"}
    response = seller_client.post("/api/sales/", data, **JSON)
    assert response.json()["total"] == "250.00"


def test_if_one_product_is_short_nothing_is_saved(seller_client, product, towel):
    response = sell(seller_client, (product, 2), (towel, 2))
    assert response.status_code == 409
    assert response.json()["code"] == "insufficient_stock"
    assert "Toalla" in response.json()["message"]
    assert not Sale.objects.exists()
    for item, stock in ((product, 10), (towel, 1)):
        assert_movements_match_stock(item)
        assert item.stock == stock


def test_invalid_sales_are_rejected(seller_client, product, towel, customer):
    customer.is_active = False
    customer.save()
    catalog.set_product_active(towel, False)
    for response in (
        sell(seller_client),
        sell(seller_client, (product, 0)),
        sell(seller_client, (product, 1), (product, 1)),
        sell(seller_client, (towel, 1)),
    ):
        assert response.status_code == 400
        assert list(response.json()["fields"]) == ["items"]
    response = sell(seller_client, (product, 1), customer=customer.id)
    assert list(response.json()["fields"]) == ["customer"]


def test_old_sales_keep_their_prices(owner_client, owner, product):
    sale_id = sell(owner_client, (product, 1)).json()["id"]
    catalog.update_product(product, sale_price=Decimal("999"))
    catalog.register_entry(
        product_id=product.id, quantity=1, purchase_price=Decimal("500"), user=owner
    )
    body = owner_client.get(f"/api/sales/{sale_id}/").json()
    assert (body["total"], body["profit"]) == ("250.00", "50.00")


# Eliminación


def test_void_hides_sale_and_returns_stock_only_once(owner_client, owner, product):
    sale_id = sell(owner_client, (product, 3)).json()["id"]
    url = f"/api/sales/{sale_id}/"
    assert owner_client.delete(url).status_code == 204
    assert owner_client.delete(url).status_code == 404
    assert_movements_match_stock(product)
    assert product.stock == 10
    assert [m.reason for m in product.movements.all()] == ["void", "sale", "initial"]

    assert owner_client.get(url).status_code == 404
    assert owner_client.get("/api/sales/").json()["count"] == 0
    sale = Sale.objects.get()
    assert (sale.status, sale.voided_by) == ("voided", owner)
    assert sale.voided_at is not None


def test_void_returns_stock_of_a_deleted_product(owner_client, product):
    sale_id = sell(owner_client, (product, 3)).json()["id"]
    owner_client.delete(f"/api/products/{product.id}/")
    assert owner_client.delete(f"/api/sales/{sale_id}/").status_code == 204
    assert_movements_match_stock(product)
    assert (product.stock, product.is_active) == (10, False)


def test_database_rejects_voided_sale_without_who_and_when(owner):
    with pytest.raises(IntegrityError), transaction.atomic():
        Sale.objects.create(seller=owner, total=0, status="voided")


# Ventas simultáneas: la primera queda abierta a propósito mientras llega la segunda.


@pytest.mark.django_db(transaction=True)
def test_two_sales_of_the_last_unit(seller, towel):
    sale = {"seller": seller, "items": [{"product_id": towel.id, "quantity": 1}]}
    with ThreadPoolExecutor(1) as pool:
        with transaction.atomic():
            create_sale(**sale)
            second = run_in_thread(pool, create_sale, **sale)
            with pytest.raises(FutureTimeout):
                second.result(timeout=0.5)  # Está esperando que termine la primera.
        with pytest.raises(InsufficientStock):
            second.result(timeout=10)
    assert Sale.objects.count() == 1
    assert_movements_match_stock(towel)
    assert towel.stock == 0


@pytest.mark.django_db(transaction=True)
def test_two_simultaneous_voids_return_stock_once(owner, towel):
    sale = create_sale(seller=owner, items=[{"product_id": towel.id, "quantity": 1}])
    with ThreadPoolExecutor(1) as pool:
        with transaction.atomic():
            void_sale(sale_id=sale.id, user=owner)
            second = run_in_thread(pool, void_sale, sale_id=sale.id, user=owner)
            with pytest.raises(FutureTimeout):
                second.result(timeout=0.5)
        assert second.exception(timeout=10) is not None
    assert_movements_match_stock(towel)
    assert towel.stock == 1


# Clientes


def test_customer_purchases_ignore_voided_sales(owner_client, product, customer):
    sell(owner_client, (product, 2), customer=customer.id)
    voided = sell(owner_client, (product, 3), customer=customer.id).json()["id"]
    sell(owner_client, (product, 1))
    owner_client.delete(f"/api/sales/{voided}/")

    url = f"/api/customers/{customer.id}/"
    assert owner_client.get(url).json()["purchase_count"] == 1
    assert owner_client.get(f"/api/sales/?customer={customer.id}").json()["count"] == 1
    assert owner_client.get(f"{url}products/").json()["results"] == [
        {"product": product.id, "name": "Sábana", "quantity": 2}
    ]


def test_deleted_customer_is_hidden_but_sales_remain(owner_client, product, customer):
    sell(owner_client, (product, 1), customer=customer.id)
    url = f"/api/customers/{customer.id}/"
    assert owner_client.delete(url).status_code == 204
    assert owner_client.get("/api/customers/").json()["count"] == 0
    assert owner_client.get("/api/customers/?deleted=true").json()["count"] == 1
    sale = owner_client.get("/api/sales/").json()["results"][0]
    assert sale["customer"]["name"] == "Ana Ficticia"
    assert owner_client.post(f"{url}restore/").json()["purchase_count"] == 1


def test_owner_edits_customer_and_only_name_is_required(owner_client):
    created = owner_client.post("/api/customers/", {"name": "Beto Ficticio"}, **JSON)
    assert (created.status_code, created.json()["purchase_count"]) == (201, 0)
    url = f"/api/customers/{created.json()['id']}/"
    assert owner_client.patch(url, {"phone": "000-0002"}, **JSON).json()["phone"] == "000-0002"
    assert owner_client.get("/api/customers/?search=0002").json()["count"] == 1
    assert list(owner_client.post("/api/customers/", {}, **JSON).json()["fields"]) == ["name"]


# Permisos

OWNER_ONLY = [
    ("get", "/api/sales/"),
    ("get", "/api/sales/{sale}/"),
    ("delete", "/api/sales/{sale}/"),
    ("get", "/api/customers/{customer}/"),
    ("patch", "/api/customers/{customer}/"),
    ("delete", "/api/customers/{customer}/"),
    ("post", "/api/customers/{customer}/restore/"),
    ("get", "/api/customers/{customer}/products/"),
]


def test_seller_sells_and_creates_customers_without_seeing_private_data(seller_client, product):
    data = {"name": "Ana Ficticia", "phone": "000-0001", "address": "Calle Falsa 1"}
    created = seller_client.post("/api/customers/", data, **JSON)
    assert created.status_code == 201
    listed = seller_client.get("/api/customers/").json()["results"][0]
    assert set(created.json()) == set(listed) == {"id", "name", "phone"}

    sale = sell(seller_client, (product, 1), customer=created.json()["id"]).json()
    assert set(sale) == {"id", "customer", "items", "total", "created_at"}
    assert set(sale["customer"]) == {"id", "name", "phone"}
    assert set(sale["items"][0]) == {"product", "name", "quantity", "sale_price"}


def test_owner_only_routes(client, seller_client, seller, product, customer):
    sale = create_sale(seller=seller, items=[{"product_id": product.id, "quantity": 1}])
    for method, route in OWNER_ONLY:
        url = route.format(sale=sale.id, customer=customer.id)
        assert getattr(seller_client, method)(url, {}, **JSON).status_code == 403, url
        assert getattr(client, method)(url, {}, **JSON).status_code == 401, url
    for url in ("/api/sales/", "/api/customers/"):
        assert client.post(url, {}, **JSON).status_code == 401
    sale.refresh_from_db()
    assert sale.status == "completed"
