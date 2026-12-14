from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


def format_indian_number(value) -> str:
    """Format a numeric value using Indian numbering system commas (e.g. 1,24,999.00)."""
    try:
        dec = Decimal(str(value)).quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError, ValueError):
        return '0.00'

    sign = '-' if dec < 0 else ''
    dec = abs(dec)
    int_part, frac_part = f'{dec:.2f}'.split('.')
    if len(int_part) <= 3:
        grouped = int_part
    else:
        last_three = int_part[-3:]
        rest = int_part[:-3]
        pairs = []
        while len(rest) > 2:
            pairs.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            pairs.append(rest)
        grouped = ','.join(reversed(pairs)) + ',' + last_three
    return f'{sign}{grouped}.{frac_part}'


@register.filter(name='inr')
def inr(value) -> str:
    """Format a price or amount in Indian Rupees (₹)."""
    return f'\u20b9{format_indian_number(value)}'
