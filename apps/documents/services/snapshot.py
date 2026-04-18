"""Snapshot figé (entreprise, partenaire, lignes, totaux) pour PDF / audit."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.documents.models import CompanyConfig, Document, PaymentModality
from apps.documents.services.totals import TotalsResult, compute_totals_for_document


def _decimal_str(d: Decimal) -> str:
    return format(d, 'f')


def _json_sanitize(obj: Any) -> Any:
    """Rend une structure JSON-serialisable (évite gettext_lazy __proxy__, Decimal, dates…)."""
    if obj is None or isinstance(obj, (bool, int, float)):
        return obj
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        return {str(k): _json_sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_sanitize(v) for v in obj]
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    return str(obj)


def _company_logo_abs_uri(company: CompanyConfig) -> str:
    if company.logo and company.logo.name:
        try:
            p = Path(company.logo.path)
            if p.exists():
                return p.as_uri()
        except Exception:
            pass
    path = Path(settings.BASE_DIR) / 'static' / 'branding' / 'ibihub-logo.png'
    return path.as_uri() if path.exists() else ''


def _partner_logo_abs_uri(partner) -> str:
    if partner and getattr(partner, 'logo', None) and partner.logo.name:
        try:
            p = Path(partner.logo.path)
            if p.exists():
                return p.as_uri()
        except Exception:
            pass
    return ''


def _partner_billing_snapshot(partner) -> dict[str, Any]:
    return {
        'name': partner.name,
        'legal_name': partner.legal_name or '',
        'email': partner.email or '',
        'phone': partner.phone or '',
        'address': partner.address or '',
        'city': partner.city or '',
        'zip_code': partner.zip_code or '',
        'country': partner.country or '',
        'billing_lines': list(partner.billing_lines),
        'logo_uri': _partner_logo_abs_uri(partner),
    }


def _company_snapshot(company: CompanyConfig) -> dict[str, Any]:
    return {
        'legal_name': company.legal_name,
        'trading_name': company.trading_name,
        'slogan': company.slogan or '',
        'address': company.address or '',
        'city': company.city or '',
        'country': company.country or '',
        'phone': company.phone or '',
        'email': company.email or '',
        'website': company.website or '',
        'iban': company.iban or '',
        'bic': company.bic or '',
        'capital_social': company.capital_social or '',
        'legal_mentions': company.legal_mentions or '',
    }


def _document_public_snapshot(document: Document) -> dict[str, Any]:
    modality = document.payment_modality or PaymentModality.BANK
    labels = dict(PaymentModality.choices)
    modality_label = labels.get(modality, '') or ''
    return {
        'number': document.number,
        'kind': document.kind,
        'status': document.status,
        'issue_date': document.issue_date.isoformat() if document.issue_date else None,
        'due_date': document.due_date.isoformat() if document.due_date else None,
        'delivery_date': document.delivery_date.isoformat() if document.delivery_date else None,
        'discount_percent': _decimal_str(document.discount_percent),
        'vat_rate': _decimal_str(document.vat_rate),
        'payment_terms': document.payment_terms or '',
        'delivery_terms': document.delivery_terms or '',
        'payment_modality': modality,
        'payment_modality_label': str(modality_label),
        'bank_details': document.bank_details or '',
        'closing_message': document.closing_message or '',
        'convention_title': document.convention_title or '',
        'convention_place': document.convention_place or '',
        'convention_articles': document.convention_articles or [],
        'signature_image': (document.signature_image or '')[:1_500_000],
    }


def _lines_snapshot(document: Document) -> list[dict[str, Any]]:
    rows = []
    for line in document.lines.all().order_by('position', 'id'):
        net = line.line_net
        rows.append(
            {
                'reference': line.reference or '',
                'designation': line.designation,
                'quantity': _decimal_str(line.quantity),
                'unit_price': _decimal_str(line.unit_price),
                'line_net': _decimal_str(net),
            }
        )
    return rows


def _totals_snapshot(totals: TotalsResult) -> dict[str, str]:
    return {
        'subtotal': _decimal_str(totals.subtotal),
        'discount_amount': _decimal_str(totals.discount_amount),
        'net_after_discount': _decimal_str(totals.net_after_discount),
        'vat_amount': _decimal_str(totals.vat_amount),
        'total_ttc': _decimal_str(totals.total_ttc),
    }


def build_frozen_snapshot(document: Document) -> dict[str, Any]:
    """
    Capture l'état courant (après enregistrement des lignes) pour figer le rendu PDF.
    À appeler au passage en PAID / SIGNED.
    """
    company = CompanyConfig.get_solo()
    partner = document.partner
    totals = compute_totals_for_document(document)
    payload = {
        'version': 1,
        'frozen_at': timezone.now().isoformat(),
        'company': _company_snapshot(company),
        'company_logo_uri': _company_logo_abs_uri(company),
        'partner': _partner_billing_snapshot(partner),
        'totals': _totals_snapshot(totals),
        'lines': _lines_snapshot(document),
        'document': _document_public_snapshot(document),
    }
    return _json_sanitize(payload)


def totals_from_frozen(fd: dict[str, Any]) -> TotalsResult:
    t = fd['totals']
    return TotalsResult(
        subtotal=Decimal(t['subtotal']),
        discount_amount=Decimal(t['discount_amount']),
        net_after_discount=Decimal(t['net_after_discount']),
        vat_amount=Decimal(t['vat_amount']),
        total_ttc=Decimal(t['total_ttc']),
    )


def parse_iso_date(value: str | None) -> date | None:
    if not value:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])
