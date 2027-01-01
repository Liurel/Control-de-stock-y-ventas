from datetime import datetime, time, timedelta

from django.utils import timezone


def day_start(day):
    """Medianoche argentina de ese día. La base guarda en UTC, tres horas adelante."""
    return timezone.make_aware(datetime.combine(day, time.min))


def days_between(start, end):
    """Límites para filtrar del primer al último día inclusive: desde <= fecha < hasta."""
    return day_start(start), day_start(end + timedelta(days=1))
