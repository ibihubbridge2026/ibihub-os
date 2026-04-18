from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING, Iterable, Mapping, Sequence, Union

if TYPE_CHECKING:
    from apps.documents.models import LineItem

LineLike = Union['LineItem', Mapping[str, object]]


@dataclass(frozen=True)
class TotalsResult:
    subtotal: Decimal
    discount_amount: Decimal
    net_after_discount: Decimal
    vat_amount: Decimal
    total_ttc: Decimal


def _to_decimal(value: object, default: str = '0') -> Decimal:
    if value is None:
        return Decimal(default)
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _line_net(line: LineLike) -> Decimal:
    if hasattr(line, 'quantity') and hasattr(line, 'unit_price'):
        q = _to_decimal(getattr(line, 'quantity'))
        p = _to_decimal(getattr(line, 'unit_price'))
        return (q * p).quantize(Decimal('0.01'))
    assert isinstance(line, Mapping)
    q = _to_decimal(line.get('quantity', 0))
    p = _to_decimal(line.get('unit_price', 0))
    return (q * p).quantize(Decimal('0.01'))


def compute_totals_from_lines(
    lines: Sequence[LineLike],
    discount_percent: object,
    vat_rate: object,
) -> TotalsResult:
    """Calcule sous-total, remise, TVA et total TTC à partir de lignes (modèles ou dicts)."""
    subtotal = sum((_line_net(line) for line in lines), start=Decimal('0'))
    d_pct = _to_decimal(discount_percent, '0')
    v_pct = _to_decimal(vat_rate, '18')
    discount_amount = (subtotal * (d_pct / Decimal('100'))).quantize(Decimal('0.01'))
    net_after_discount = (subtotal - discount_amount).quantize(Decimal('0.01'))
    vat_amount = (net_after_discount * (v_pct / Decimal('100'))).quantize(Decimal('0.01'))
    total_ttc = (net_after_discount + vat_amount).quantize(Decimal('0.01'))
    return TotalsResult(
        subtotal=subtotal,
        discount_amount=discount_amount,
        net_after_discount=net_after_discount,
        vat_amount=vat_amount,
        total_ttc=total_ttc,
    )


def compute_totals_for_document(document) -> TotalsResult:
    lines: Iterable = document.lines.all()
    return compute_totals_from_lines(
        list(lines),
        document.discount_percent,
        document.vat_rate,
    )
