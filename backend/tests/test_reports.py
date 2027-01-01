"""Un caso calculado a mano. "Hoy" es el jueves 10/12/2026 a las 15:00 en Argentina.

| Venta        | Qué                            | Facturación | Costo |
| 10/11 23:30  | 1 toalla                       | 100         | 80    |
| 15/11        | 1 toalla (fuera del tramo)     | 100         | 80    |
| 30/11 23:59  | 1 toalla (en UTC ya es 1/12)   | 100         | 80    |
| 01/12 00:00  | 2 sábanas a Ana, a 250/200     | 500         | 400   |
| 05/12        | 5 toallas, eliminada           | -           | -     |
| 10/12 12:00  | 1 sábana a 360/240 y 3 toallas | 660         | 480   |

Del 1 al 10/12: facturación 1160, costo 880, ganancia 280 (31,8 %), 2 ventas.
Del 1 al 10/11: facturación 100, ganancia 20, 1 venta.
"""

from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from catalog import services as catalog
from catalog.models import Tag
from reports import services
from sales.models import Customer, Sale
from sales.services import create_sale, void_sale

pytestmark = pytest.mark.django_db
ARGENTINA = ZoneInfo("America/Argentina/Buenos_Aires")


def at(*args):
    return datetime(*args, tzinfo=ARGENTINA)


@pytest.fixture(autouse=True)
def now(monkeypatch):
    monkeypatch.setattr(services, "current_time", lambda: at(2026, 12, 10, 15, 0))


@pytest.fixture
def case(owner):
    blue, white = (Tag.objects.create(type="color", name=name) for name in ("Azul", "Blanco"))
    sheets = Tag.objects.create(type="product_type", name="Sábanas")
    prices = {"purchase_price": Decimal(200), "sale_price": Decimal(250)}
    sheet = catalog.create_product(
        user=owner, name="Sábana", stock=50, tags=[blue, white, sheets], **prices
    )
    prices = {"purchase_price": Decimal(80), "sale_price": Decimal(100)}
    towel = catalog.create_product(user=owner, name="Toalla", stock=50, tags=[blue], **prices)
    ana = Customer.objects.create(name="Ana Ficticia")

    def sell(moment, *items, customer=None):
        items = [{"product_id": p.id, "quantity": q} for p, q in items]
        sale = create_sale(seller=owner, items=items, customer=customer)
        Sale.objects.filter(pk=sale.pk).update(created_at=moment)
        return sale

    sell(at(2026, 11, 10, 23, 30), (towel, 1))
    sell(at(2026, 11, 15, 12), (towel, 1))
    sell(at(2026, 11, 30, 23, 59, 59), (towel, 1))
    sell(at(2026, 12, 1), (sheet, 2), customer=ana)
    void_sale(sale_id=sell(at(2026, 12, 5, 12), (towel, 5)).id, user=owner)
    catalog.register_entry(product_id=sheet.id, quantity=1, purchase_price=Decimal(240), user=owner)
    sheet.refresh_from_db()
    catalog.update_product(sheet, sale_price=Decimal(360))
    sell(at(2026, 12, 10, 12), (sheet, 1), (towel, 3))


def summary(client, query):
    response = client.get(f"/api/reports/summary/?{query}")
    assert response.status_code == 200
    return response.json()


def breakdown(client, query):
    rows = client.get(f"/api/reports/breakdown/?period=month&{query}").json()
    return [(r["name"], r["units"], r["revenue"], r["profit"]) for r in rows]


def test_month_matches_the_hand_calculated_case(owner_client, case):
    body = summary(owner_client, "period=month")
    assert body["current"] == {
        "start": "2026-12-01",
        "end": "2026-12-10",
        "sales_count": 2,
        "revenue": "1160.00",
        "profit": "280.00",
        "profit_percent": "31.8",
        "average_ticket": "580.00",
    }
    previous = body["previous"]
    assert (previous["start"], previous["end"]) == ("2026-11-01", "2026-11-10")
    assert (previous["revenue"], previous["profit"]) == ("100.00", "20.00")
    assert body["change"] == {"revenue": "1060.0", "profit": "1300.0", "sales_count": "100.0"}


def test_evolution_has_one_point_per_day_and_adds_up(owner_client, case):
    evolution = summary(owner_client, "period=month")["evolution"]
    revenues = [point["revenue"] for point in evolution["points"]]
    assert evolution["unit"] == "day"
    assert revenues == ["500.00"] + ["0.00"] * 8 + ["660.00"]


def test_sales_near_midnight_count_on_the_argentine_date(owner_client, case):
    november = summary(owner_client, "period=day&date=2026-11-30")
    december = summary(owner_client, "period=day&date=2026-12-01")
    assert november["current"]["revenue"] == "100.00"
    assert november["evolution"]["points"][23]["revenue"] == "100.00"
    assert december["current"]["revenue"] == "500.00"
    assert december["evolution"]["points"][0]["revenue"] == "500.00"


def test_year_groups_by_month(owner_client, case):
    evolution = summary(owner_client, "period=year")["evolution"]
    revenues = [point["revenue"] for point in evolution["points"]]
    assert (evolution["unit"], len(revenues)) == ("month", 12)
    assert revenues[10:] == ["300.00", "1160.00"]


def test_breakdowns(owner_client, case):
    assert breakdown(owner_client, "by=product") == [
        ("Sábana", 3, "860.00", "220.00"),
        ("Toalla", 3, "300.00", "60.00"),
    ]
    assert breakdown(owner_client, "by=customer") == [
        ("Sin identificar", 4, "660.00", "180.00"),
        ("Ana Ficticia", 2, "500.00", "100.00"),
    ]
    # La sábana es azul y blanca: suma en las dos.
    assert breakdown(owner_client, "by=tag&tag_type=color") == [
        ("Azul", 6, "1160.00", "280.00"),
        ("Blanco", 3, "860.00", "220.00"),
    ]
    assert breakdown(owner_client, "by=tag&tag_type=product_type") == [
        ("Sábanas", 3, "860.00", "220.00")
    ]


def test_period_without_sales(owner_client):
    body = summary(owner_client, "period=week")
    assert body["current"]["revenue"] == "0.00"
    assert body["current"]["profit_percent"] is None
    assert body["current"]["average_ticket"] is None
    assert body["change"] == {"revenue": None, "profit": None, "sales_count": None}
    assert breakdown(owner_client, "by=product") == []


def test_sales_list_can_be_filtered_by_period(owner_client, case):
    def count(query):
        return owner_client.get(f"/api/sales/?{query}").json()["count"]

    assert count("start=2026-12-01&end=2026-12-10") == 2
    assert count("start=2026-11-30&end=2026-11-30") == 1


@pytest.mark.parametrize(
    ("kind", "options", "current", "previous"),
    [
        # En curso: el mismo tramo del período anterior.
        ("week", {}, ((12, 7), (12, 10)), ((11, 30), (12, 3))),
        ("month", {}, ((12, 1), (12, 10)), ((11, 1), (11, 10))),
        # Terminados: el período anterior completo.
        ("week", {"day": date(2026, 12, 6)}, ((11, 30), (12, 6)), ((11, 23), (11, 29))),
        ("month", {"day": date(2026, 3, 5)}, ((3, 1), (3, 31)), ((2, 1), (2, 28))),
        # Rango libre: la misma cantidad de días inmediatamente anteriores.
        (
            "range",
            {"start": date(2026, 11, 11), "end": date(2026, 11, 20)},
            ((11, 11), (11, 20)),
            ((11, 1), (11, 10)),
        ),
    ],
)
def test_periods(kind, options, current, previous):
    for period, (start, end) in zip(
        services.get_periods(kind, **options), (current, previous), strict=True
    ):
        assert (period.start, period.end) == (date(2026, *start), date(2026, *end))


def test_month_in_progress_against_a_shorter_month(monkeypatch):
    monkeypatch.setattr(services, "current_time", lambda: at(2026, 3, 30, 12))
    _, previous = services.get_periods("month")
    assert (previous.start, previous.end) == (date(2026, 2, 1), date(2026, 2, 28))


def test_year_in_progress_on_leap_day(monkeypatch):
    monkeypatch.setattr(services, "current_time", lambda: at(2028, 2, 29, 12))
    _, previous = services.get_periods("year")
    assert (previous.start, previous.end) == (date(2027, 1, 1), date(2027, 2, 28))


def test_today_is_compared_with_yesterday_until_the_same_hour():
    _, previous = services.get_periods("day")
    assert previous.until == at(2026, 12, 9, 15, 0)
    _, previous = services.get_periods("day", day=date(2026, 12, 1))
    assert previous.until == at(2026, 12, 1)


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("", "period"),
        ("period=siglo", "period"),
        ("period=range&start=2026-01-01", "end"),
        ("period=range&start=2026-02-01&end=2026-01-01", "end"),
        ("period=day&date=0001-01-01", "date"),
    ],
)
def test_invalid_periods(owner_client, query, field):
    response = owner_client.get(f"/api/reports/summary/?{query}")
    assert response.status_code == 400
    assert list(response.json()["fields"]) == [field]


def test_reports_are_owner_only(client, seller_client):
    for name in ("summary", "breakdown"):
        url = f"/api/reports/{name}/?period=month&by=product"
        assert client.get(url).status_code == 401
        assert seller_client.get(url).status_code == 403
