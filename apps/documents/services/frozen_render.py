"""Assemblage du contexte template PDF/HTML à partir de frozen_data."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from decimal import Decimal

from apps.documents.models import PaymentModality
from apps.documents.services.snapshot import parse_iso_date, totals_from_frozen


def _line_ns(row: dict[str, Any]) -> SimpleNamespace:
    return SimpleNamespace(
        reference=row.get('reference', ''),
        designation=row.get('designation', ''),
        quantity=row.get('quantity'),
        unit_price=row.get('unit_price'),
        line_net=row.get('line_net'),
    )


def _company_ns(data: dict[str, Any]) -> SimpleNamespace:
    return SimpleNamespace(**data)


def _partner_ns(data: dict[str, Any]) -> SimpleNamespace:
    lines = data.get('billing_lines') or []
    ns = SimpleNamespace(
        name=data.get('name', ''),
        legal_name=data.get('legal_name', ''),
        email=data.get('email', ''),
        phone=data.get('phone', ''),
        address=data.get('address', ''),
        city=data.get('city', ''),
        zip_code=data.get('zip_code', ''),
        country=data.get('country', ''),
        logo_uri=data.get('logo_uri', ''),
    )
    ns.billing_lines = lines
    return ns


def _doc_ns(document, doc_snap: dict[str, Any]) -> SimpleNamespace:
    modality = doc_snap.get('payment_modality') or PaymentModality.BANK
    label = doc_snap.get('payment_modality_label') or dict(PaymentModality.choices).get(modality, '')

    def get_payment_modality_display():
        return label

    ns = SimpleNamespace()
    ns.number = doc_snap.get('number') or document.number
    ns.kind = doc_snap.get('kind') or document.kind
    ns.status = doc_snap.get('status') or document.status
    ns.issue_date = parse_iso_date(doc_snap.get('issue_date')) or document.issue_date
    ns.due_date = parse_iso_date(doc_snap.get('due_date'))
    ns.delivery_date = parse_iso_date(doc_snap.get('delivery_date'))
    try:
        ns.discount_percent = Decimal(str(doc_snap.get('discount_percent', document.discount_percent)))
    except Exception:
        ns.discount_percent = document.discount_percent
    try:
        ns.vat_rate = Decimal(str(doc_snap.get('vat_rate', document.vat_rate)))
    except Exception:
        ns.vat_rate = document.vat_rate
    ns.payment_terms = doc_snap.get('payment_terms', '')
    ns.delivery_terms = doc_snap.get('delivery_terms', '')
    ns.payment_modality = modality
    ns.bank_details = doc_snap.get('bank_details', '')
    ns.closing_message = doc_snap.get('closing_message', '')
    ns.convention_title = doc_snap.get('convention_title', '')
    ns.convention_place = doc_snap.get('convention_place', '')
    ns.convention_articles = doc_snap.get('convention_articles') or []
    ns.internal_notes = ''
    ns.get_payment_modality_display = get_payment_modality_display
    ns.signature_image = (doc_snap.get('signature_image') or document.signature_image or '')[:1_500_000]
    return ns


def build_context_from_frozen(document, *, for_pdf: bool) -> dict[str, Any] | None:
    fd = document.frozen_data
    if not isinstance(fd, dict) or not fd.get('version'):
        return None
    doc_snap = fd.get('document') or {}
    lines = [_line_ns(r) for r in (fd.get('lines') or [])]
    totals = totals_from_frozen(fd)
    company = _company_ns(fd.get('company') or {})
    partner = _partner_ns(fd.get('partner') or {})
    doc_ns = _doc_ns(document, doc_snap)
    logo_uri = fd.get('company_logo_uri') or ''
    return {
        'doc': doc_ns,
        'company': company,
        'partner': partner,
        'lines': lines,
        'totals': totals,
        'for_pdf': for_pdf,
        'logo_uri': logo_uri,
        'signature_image': doc_ns.signature_image,
        'use_frozen': True,
    }
