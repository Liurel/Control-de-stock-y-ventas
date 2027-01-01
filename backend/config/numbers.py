from decimal import ROUND_HALF_UP, Decimal


def percent(part, whole):
    """Porcentaje con un decimal. Si la base es cero no existe, y devuelve None."""
    if not whole:
        return None
    return (part * Decimal(100) / whole).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
