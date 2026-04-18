"""Validation stricte des payloads JSON (sauvegarde document) — ne pas faire confiance au front."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from apps.documents.models import DocumentKind
from apps.documents.services.totals import TotalsResult, compute_totals_from_lines


class SaveValidationError(Exception):
    """Erreur métier / sécurité renvoyée en HTTP 400."""

    def __init__(self, message: str, code: str = 'validation_error'):
        super().__init__(message)
        self.code = code
        self.message = message


def _to_positive_decimal(value: object, *, field: str, allow_zero: bool = False) -> Decimal:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as e:
        raise SaveValidationError(f'« {field} » : nombre invalide.', code='invalid_number') from e
    if d < 0:
        raise SaveValidationError(f'« {field} » ne peut pas être négatif.', code='negative_value')
    if not allow_zero and d <= 0:
        raise SaveValidationError(f'« {field} » doit être strictement positif.', code='non_positive_value')
    return d


def _vat_discount_coherent(discount_pct: Decimal, vat_pct: Decimal) -> None:
    if discount_pct < 0 or discount_pct > Decimal('100'):
        raise SaveValidationError('La remise doit être comprise entre 0 et 100 %.', code='invalid_discount')
    if vat_pct < 0 or vat_pct > Decimal('100'):
        raise SaveValidationError('Le taux de TVA doit être compris entre 0 et 100 %.', code='invalid_vat')


def validate_and_normalize_lines(
    payload: dict[str, Any],
    *,
    kind: str,
) -> tuple[list[dict[str, Any]], TotalsResult]:
    """
    Valide les lignes, recalcule les totaux côté serveur.
    Retourne des dicts prêts pour LineItem (quantities / prices en Decimal-friendly str).
    """
    raw_lines = payload.get('lines')
    if kind in (DocumentKind.INVOICE, DocumentKind.PURCHASE_ORDER):
        if not raw_lines or not isinstance(raw_lines, list):
            raise SaveValidationError('Au moins une ligne article est obligatoire.', code='lines_required')
    elif not raw_lines:
        raw_lines = [{'reference': '', 'designation': '—', 'quantity': '1', 'unit_price': '0'}]

    discount_pct = _to_positive_decimal(payload.get('discount_percent') or '0', field='Remise %', allow_zero=True)
    vat_pct = _to_positive_decimal(payload.get('vat_rate') or '18', field='TVA %', allow_zero=True)
    _vat_discount_coherent(discount_pct, vat_pct)

    normalized: list[dict[str, Any]] = []
    for i, row in enumerate(raw_lines):
        if not isinstance(row, dict):
            raise SaveValidationError(f'Ligne {i + 1} : format invalide.', code='invalid_line')
        qty = _to_positive_decimal(row.get('quantity', 0), field=f'Quantité ligne {i + 1}', allow_zero=False)
        price = _to_positive_decimal(row.get('unit_price', 0), field=f'Prix unitaire ligne {i + 1}', allow_zero=True)
        designation = (row.get('designation') or '').strip() or '—'
        reference = (row.get('reference') or '').strip()[:64]
        normalized.append(
            {
                'reference': reference,
                'designation': designation[:512],
                'quantity': str(qty),
                'unit_price': str(price),
            }
        )

    totals = compute_totals_from_lines(normalized, discount_pct, vat_pct)

    client_total = payload.get('client_total_ttc')
    if client_total is not None and client_total != '':
        try:
            client_dec = Decimal(str(client_total)).quantize(Decimal('0.01'))
        except (InvalidOperation, ValueError) as e:
            raise SaveValidationError('Total TTC client invalide.', code='invalid_client_total') from e
        diff = abs(client_dec - totals.total_ttc)
        if diff > Decimal('0.02'):
            raise SaveValidationError(
                'Écart détecté sur le total TTC : les montants ont été recalculés côté serveur. '
                'Veuillez rafraîchir la page et réessayer.',
                code='total_ttc_mismatch',
            )

    return normalized, totals
