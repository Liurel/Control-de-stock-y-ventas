from decimal import Decimal

from rest_framework import renderers
from rest_framework.utils.encoders import JSONEncoder


class DecimalAsTextEncoder(JSONEncoder):
    """DRF pasa los Decimal sueltos a float; el dinero sale como texto para no perder exactitud."""

    def default(self, obj):
        return str(obj) if isinstance(obj, Decimal) else super().default(obj)


class JSONRenderer(renderers.JSONRenderer):
    encoder_class = DecimalAsTextEncoder
