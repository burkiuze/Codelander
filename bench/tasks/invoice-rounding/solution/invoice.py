"""Invoice math. Money is always Decimal, rounded to cents with ROUND_HALF_UP."""

from decimal import ROUND_HALF_UP, Decimal  # noqa: F401


def line_total(unit_price, qty, discount_pct=0):
    """Total for one invoice line, as a Decimal rounded to cents (ROUND_HALF_UP).

    unit_price is a str or Decimal such as "19.99"; qty is an int; discount_pct
    is a percentage (e.g. 10 for 10%) applied to the line before rounding.
    """
    raw = Decimal(str(unit_price)) * qty * (1 - Decimal(str(discount_pct)) / 100)
    return raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def invoice_total(lines, tax_pct):
    """Invoice total as a Decimal rounded to cents (ROUND_HALF_UP).

    lines is a list of (unit_price, qty, discount_pct). Each line is rounded
    first; tax_pct is then applied to the sum of the rounded lines and the
    result is rounded again. An empty invoice totals Decimal("0.00").
    """
    subtotal = sum((line_total(*line) for line in lines), Decimal("0"))
    total = subtotal * (1 + Decimal(str(tax_pct)) / 100)
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
