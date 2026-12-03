from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def money(value) -> Decimal:
    """Arrondit un montant à 2 décimales (arrondi commercial)."""
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)
