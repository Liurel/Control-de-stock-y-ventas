"""Métricas de ventas. Las fórmulas están definidas en docs/PLAN.md."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, F, Sum
from django.db.models.functions import TruncDay, TruncHour, TruncMonth
from django.utils import timezone

from config.dates import day_start, days_between
from config.numbers import percent
from sales.models import Sale, SaleItem

CENTS = Decimal("0.01")
MONEY = DecimalField(max_digits=30, decimal_places=2)
TOTALS = {
    "revenue": Sum(F("quantity") * F("sale_price"), output_field=MONEY),
    "cost": Sum(F("quantity") * F("purchase_price"), output_field=MONEY),
}


def current_time():
    return timezone.localtime()


@dataclass(frozen=True)
class Period:
    start: date
    end: date  # Último día, incluido.
    until: datetime  # Instante final, sin incluir.

    @classmethod
    def of_days(cls, start, end):
        return cls(start, end, days_between(start, end)[1])


def same_day(year, month, day):
    """El 31 de un mes corto pasa a ser su último día."""
    return date(year, month, min(day, monthrange(year, month)[1]))


def get_periods(kind, *, day=None, start=None, end=None):
    """Devuelve el período pedido y el anterior con el que se compara."""
    now = current_time()
    today = now.date()
    day = day or today

    if kind == "day":
        start = end = day
    elif kind == "week":
        start = day - timedelta(days=day.weekday())  # Lunes.
        end = start + timedelta(days=6)
    elif kind == "month":
        start, end = day.replace(day=1), same_day(day.year, day.month, 31)
    elif kind == "year":
        start, end = date(day.year, 1, 1), date(day.year, 12, 31)

    in_progress = start <= today <= end
    if in_progress:
        end = today  # Se compara el mismo tramo: del 1 al 10 contra del 1 al 10.
    current = Period.of_days(start, end)

    if kind == "month":
        last = start - timedelta(days=1)
        previous_start = last.replace(day=1)
        previous_end = same_day(last.year, last.month, end.day) if in_progress else last
    elif kind == "year":
        previous_start = date(start.year - 1, 1, 1)
        previous_end = same_day(end.year - 1, end.month, end.day)
    else:
        length = 7 if kind == "week" else (end - start).days + 1
        previous_start = start - timedelta(days=length)
        previous_end = previous_start + (end - start)
    previous = Period.of_days(previous_start, previous_end)

    if kind == "day" and in_progress:
        # Hoy recién va por la mitad: se compara con ayer hasta la misma hora.
        previous = Period(previous_start, previous_end, now - timedelta(days=1))
    return current, previous


def sold_items(period):
    return SaleItem.objects.filter(
        sale__status=Sale.Status.COMPLETED,
        sale__created_at__gte=day_start(period.start),
        sale__created_at__lt=period.until,
    )


def with_profit(row):
    """Completa una fila de la base, que trae facturación y costo, con la ganancia."""
    revenue = (row.pop("revenue") or Decimal(0)).quantize(CENTS)
    cost = (row.pop("cost") or Decimal(0)).quantize(CENTS)
    profit = revenue - cost
    return row | {"revenue": revenue, "profit": profit, "profit_percent": percent(profit, cost)}


def get_totals(period):
    row = sold_items(period).aggregate(**TOTALS, sales_count=Count("sale", distinct=True))
    totals = with_profit(row)
    count = totals["sales_count"]
    ticket = (totals["revenue"] / count).quantize(CENTS) if count else None
    return {"start": period.start, "end": period.end} | totals | {"average_ticket": ticket}


def get_change(current, previous):
    """Variación porcentual. Si antes no hubo nada, no hay contra qué comparar."""
    return {
        name: percent(current[name] - previous[name], abs(previous[name]))
        for name in ("revenue", "profit", "sales_count")
    }


def get_evolution(kind, period):
    """Un punto por hora, día o mes, con ceros donde no hubo ventas."""
    days = [period.start + timedelta(days=n) for n in range((period.end - period.start).days + 1)]
    if kind == "day":
        unit, trunc = "hour", TruncHour
        points = [day_start(period.start) + timedelta(hours=n) for n in range(24)]
    elif kind == "year" or len(days) > 62:
        unit, trunc = "month", TruncMonth
        points = [day_start(d) for d in sorted({d.replace(day=1) for d in days})]
    else:
        unit, trunc = "day", TruncDay
        points = [day_start(d) for d in days]

    rows = (
        sold_items(period)
        .annotate(moment=trunc("sale__created_at"))
        .values("moment")
        .annotate(**TOTALS)
        .order_by("moment")
    )
    by_moment = {row["moment"]: row for row in rows}
    empty = {"revenue": None, "cost": None}
    return {
        "unit": unit,
        "points": [with_profit(by_moment.get(p, {"moment": p} | empty)) for p in points],
    }


def get_summary(kind, **options):
    current, previous = get_periods(kind, **options)
    current_totals, previous_totals = get_totals(current), get_totals(previous)
    return {
        "current": current_totals,
        "previous": previous_totals,
        "change": get_change(current_totals, previous_totals),
        "evolution": get_evolution(kind, current),
    }


def get_breakdown(kind, *, by, tag_type=None, **options):
    """Agrupa por cliente, producto o etiqueta, de mayor a menor facturación."""
    period, _ = get_periods(kind, **options)
    items = sold_items(period)
    if by == "customer":
        key, label = "sale__customer", "sale__customer__name"
    elif by == "product":
        key, label = "product", "product__name"
    else:
        # Un producto con dos etiquetas del mismo tipo suma en las dos, a propósito.
        items = items.filter(product__tags__type=tag_type)
        key, label = "product__tags", "product__tags__name"
    rows = (
        items.values(key, label)
        .annotate(units=Sum("quantity"), **TOTALS)
        .order_by("-revenue", label, key)
    )
    return [
        {"id": row.pop(key), "name": row.pop(label) or "Sin identificar"} | with_profit(row)
        for row in rows
    ]
