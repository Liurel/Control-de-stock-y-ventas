from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.models import Sum
from django.test import Client

from catalog import services
from catalog.models import Product, StockMovement, Tag

pytestmark = pytest.mark.django_db

JSON = {"content_type": "application/json"}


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


# Productos


def test_create_product_with_tags_profit_and_initial_movement(owner_client):
    tag = Tag.objects.create(type="color", name="Azul")
    data = {
        "name": "Sábana",
        "tags": [tag.id],
        "purchase_price": "200",
        "sale_price": "250",
        "stock": 5,
    }
    response = owner_client.post("/api/products/", data, **JSON)
    assert response.status_code == 201
    body = response.json()
    assert (body["profit"], body["profit_percent"]) == ("50.00", "25.0")
    assert body["tags"] == [{"id": tag.id, "type": "color", "name": "Azul"}]
    assert body["warnings"] == []
    movement = StockMovement.objects.get()
    assert (movement.reason, movement.quantity) == ("initial", 5)


def test_sale_price_below_cost_warns_without_blocking(owner_client, product):
    url = f"/api/products/{product.id}/"
    response = owner_client.patch(url, {"sale_price": "150"}, **JSON)
    assert response.status_code == 200
    assert response.json()["profit"] == "-50.00"
    assert response.json()["warnings"][0]["code"] == "sale_below_cost"


def test_free_product_has_no_profit_percent(owner_client):
    data = {"name": "Muestra", "purchase_price": "0", "sale_price": "10"}
    assert owner_client.post("/api/products/", data, **JSON).json()["profit_percent"] is None


def test_sku_is_optional_but_unique(owner_client):
    def create(sku):
        data = {"name": "X", "sku": sku, "purchase_price": "1", "sale_price": "2"}
        return owner_client.post("/api/products/", data, **JSON)

    assert [create("").status_code, create("").status_code] == [201, 201]
    assert create("A1").status_code == 201
    assert list(create("A1").json()["fields"]) == ["sku"]


@pytest.mark.parametrize("field", ["stock", "purchase_price"])
def test_stock_and_cost_cannot_be_edited_by_hand(owner_client, product, field):
    response = owner_client.patch(f"/api/products/{product.id}/", {field: 99}, **JSON)
    assert response.status_code == 400
    assert list(response.json()["fields"]) == [field]


@pytest.mark.parametrize(
    "changes", [{"stock": -1}, {"stock": 1.5}, {"sale_price": "-1"}, {"purchase_price": "NaN"}]
)
def test_invalid_product_is_rejected(owner_client, changes):
    data = {"name": "X", "purchase_price": "1", "sale_price": "2"} | changes
    response = owner_client.post("/api/products/", data, **JSON)
    assert response.status_code == 400
    assert list(response.json()["fields"]) == list(changes)


def test_delete_hides_product_keeps_history_and_can_be_restored(owner_client, product):
    url = f"/api/products/{product.id}/"
    assert owner_client.delete(url).status_code == 204
    assert owner_client.get(url).status_code == 404
    assert owner_client.get("/api/products/").json()["count"] == 0
    assert owner_client.get("/api/products/?deleted=true").json()["count"] == 1
    assert StockMovement.objects.filter(product=product).count() == 1
    entry = {"quantity": 1, "purchase_price": "1"}
    assert owner_client.post(f"{url}entries/", entry, **JSON).status_code == 404
    assert owner_client.post(f"{url}restore/").status_code == 200
    assert owner_client.get(url).status_code == 200


def test_search_and_filters(owner_client, owner, product):
    blue = Tag.objects.create(type="color", name="Azul")
    sheet = Tag.objects.create(type="product_type", name="Sábanas")
    product.tags.set([blue, sheet])
    towel = services.create_product(
        user=owner, name="Toalla", sku="TOA-1", purchase_price=1, sale_price=2, tags=[blue]
    )

    def ids(query):
        return [p["id"] for p in owner_client.get(f"/api/products/?{query}").json()["results"]]

    assert ids("search=toa-") == [towel.id]
    assert ids(f"tag={blue.id}") == [product.id, towel.id]
    assert ids(f"tag={blue.id}&tag={sheet.id}") == [product.id]
    assert ids("restock=true") == [towel.id]
    assert owner_client.get("/api/products/?tag=abc").status_code == 400


# Etiquetas


def test_tag_name_is_unique_within_its_type(owner_client):
    def create(type_, name):
        return owner_client.post("/api/tags/", {"type": type_, "name": name}, **JSON)

    assert create("color", "Azul").status_code == 201
    assert create("feature", "Azul").status_code == 201
    assert list(create("color", "AZUL").json()["fields"]) == ["name"]
    assert create("marca", "Azul").status_code == 400


# Stock


def test_entry_adds_stock_and_updates_cost(owner_client, product):
    data = {"quantity": 5, "purchase_price": "220.50"}
    response = owner_client.post(f"/api/products/{product.id}/entries/", data, **JSON)
    assert response.status_code == 201
    assert (response.json()["stock"], response.json()["purchase_price"]) == (15, "220.50")
    latest = owner_client.get(f"/api/products/{product.id}/movements/").json()["results"][0]
    assert (latest["reason"], latest["quantity"]) == ("entry", 5)
    assert latest["purchase_price"] == "220.50"
    assert_movements_match_stock(product)


@pytest.mark.parametrize(
    ("reason", "quantity", "stock", "change"),
    [("damage", 3, 7, -3), ("loss", 10, 0, -10), ("count", 8, 8, -2), ("count", 12, 12, 2)],
)
def test_adjustments_leave_a_movement(owner_client, product, reason, quantity, stock, change):
    data = {"reason": reason, "quantity": quantity, "note": "Revisión"}
    response = owner_client.post(f"/api/products/{product.id}/adjustments/", data, **JSON)
    assert response.json()["stock"] == stock
    movement = product.movements.first()
    assert (movement.reason, movement.quantity, movement.note) == (reason, change, "Revisión")
    assert_movements_match_stock(product)


def test_count_that_matches_leaves_no_movement(owner_client, product):
    data = {"reason": "count", "quantity": 10}
    url = f"/api/products/{product.id}/adjustments/"
    assert owner_client.post(url, data, **JSON).status_code == 200
    assert product.movements.count() == 1


def test_adjustment_cannot_leave_negative_stock(owner_client, product):
    data = {"reason": "damage", "quantity": 11}
    response = owner_client.post(f"/api/products/{product.id}/adjustments/", data, **JSON)
    assert response.status_code == 409
    assert response.json()["code"] == "insufficient_stock"
    assert product.movements.count() == 1
    assert_movements_match_stock(product)


def test_adjustment_requires_a_valid_reason(owner_client, product):
    url = f"/api/products/{product.id}/adjustments/"
    for data in ({"quantity": 1}, {"quantity": 1, "reason": "initial"}):
        assert list(owner_client.post(url, data, **JSON).json()["fields"]) == ["reason"]


def test_database_rejects_negative_stock(product):
    with pytest.raises(IntegrityError), transaction.atomic():
        Product.objects.filter(pk=product.pk).update(stock=-1)


@pytest.mark.django_db(transaction=True)
def test_simultaneous_entries_do_not_lose_stock(owner, product):
    workers = 8
    barrier = Barrier(workers)

    def enter(_):
        try:
            barrier.wait(timeout=10)
            services.register_entry(
                product_id=product.id, quantity=1, purchase_price=Decimal("200"), user=owner
            )
        finally:
            connection.close()

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(enter, range(workers)))
    product.refresh_from_db()
    assert product.stock == 10 + workers
    assert_movements_match_stock(product)


# Permisos

ROUTES = [
    "/api/products/",
    "/api/products/?deleted=true",
    "/api/products/{id}/",
    "/api/products/{id}/restore/",
    "/api/products/{id}/entries/",
    "/api/products/{id}/adjustments/",
    "/api/products/{id}/movements/",
    "/api/tags/",
]


def test_seller_never_receives_cost_or_profit(seller_client, owner):
    product = services.create_product(
        user=owner, name="Sábana", purchase_price=Decimal("173.91"), sale_price=Decimal("150")
    )
    seen = seller_client.get(f"/api/products/{product.id}/").json()
    allowed = {"id", "sku", "name", "tags", "sale_price", "stock", "min_stock", "needs_restock"}
    assert set(seen) == allowed

    for route in ROUTES:
        for method in ("get", "post", "patch", "put", "delete", "options"):
            url = route.format(id=product.id)
            text = getattr(seller_client, method)(url, {}, **JSON).content.decode()
            for secret in ("173.91", "-23.91", "purchase", "profit", "sale_below_cost"):
                assert secret not in text, f"{method} {url} muestra {secret}"


def test_seller_cannot_change_anything(seller_client, product):
    base = f"/api/products/{product.id}/"
    attempts = [
        ("post", "/api/products/", {"name": "X", "purchase_price": "1", "sale_price": "2"}),
        ("patch", base, {"sale_price": "1"}),
        ("delete", base, {}),
        ("post", f"{base}entries/", {"quantity": 1, "purchase_price": "1"}),
        ("post", f"{base}adjustments/", {"reason": "count", "quantity": 0}),
        ("post", "/api/tags/", {"type": "color", "name": "Rojo"}),
    ]
    for method, url, data in attempts:
        assert getattr(seller_client, method)(url, data, **JSON).status_code == 403
    product.refresh_from_db()
    assert (Product.objects.count(), product.stock, product.is_active) == (1, 10, True)
    assert not Tag.objects.exists()


def test_routes_require_login(client, product):
    for route in ROUTES:
        assert client.get(route.format(id=product.id)).status_code == 401
