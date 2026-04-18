"""Contexte commun pour les PDF/HTML (pied de page, logos partenaire, QR conventions)."""

from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path
from typing import Any

from django.conf import settings

from apps.documents.models import DocumentKind


def _partner_logo_file_uri(partner) -> str:
    if not partner or not getattr(partner, 'logo', None):
        return ''
    try:
        if not partner.logo.name:
            return ''
        p = Path(partner.logo.path)
        return p.as_uri() if p.exists() else ''
    except Exception:
        return ''


def _partner_logo_web_url(partner, request) -> str:
    if not partner or not getattr(partner, 'logo', None) or not getattr(partner, 'pk', None):
        return ''
    try:
        if not partner.logo.name:
            return ''
        if request:
            return request.build_absolute_uri(partner.logo.url)
        return partner.logo.url
    except Exception:
        return ''


def resolve_partner_logo_uri(partner, *, for_pdf: bool, request=None) -> str:
    frozen_uri = getattr(partner, 'logo_uri', '') or ''
    if frozen_uri:
        return frozen_uri
    if for_pdf:
        return _partner_logo_file_uri(partner)
    return _partner_logo_web_url(partner, request)


def footer_email_display(company) -> str:
    e = (getattr(company, 'email', None) or '').strip()
    return e or 'contact@ibihubbridge.com'


def show_convention_shell(doc) -> bool:
    k = getattr(doc, 'kind', None)
    return k in (DocumentKind.SERVICE_CONTRACT, DocumentKind.PARTNERSHIP)


def document_verify_url(document_pk: int | None) -> str:
    base = getattr(settings, 'BRIDGE_PUBLIC_BASE_URL', 'http://127.0.0.1:8000').rstrip('/')
    if document_pk:
        return f'{base}/documents/{document_pk}/html/'
    return f'{base}/'


def document_qr_png_data_uri(document_pk: int | None) -> str:
    if not document_pk:
        return ''
    try:
        import qrcode
    except ImportError:
        return ''
    url = document_verify_url(document_pk)
    img = qrcode.make(url, border=1)
    buf = BytesIO()
    img.save(buf, format='PNG')
    return 'data:image/png;base64,' + base64.standard_b64encode(buf.getvalue()).decode('ascii')


def enrich_pdf_template_context(
    document,
    ctx: dict[str, Any],
    *,
    for_pdf: bool,
    request=None,
) -> None:
    """Mutates ctx in place with keys used by PDF partials."""
    doc = ctx['doc']
    company = ctx['company']
    partner = ctx['partner']
    ctx['footer_email_display'] = footer_email_display(company)
    ctx['partner_logo_uri'] = resolve_partner_logo_uri(partner, for_pdf=for_pdf, request=request)
    ctx['show_convention_shell'] = show_convention_shell(doc)
    pk = getattr(document, 'pk', None) if document is not None else None
    ctx['document_verify_url'] = document_verify_url(pk)
    ctx['endpage_qr_data_uri'] = document_qr_png_data_uri(pk) if ctx['show_convention_shell'] else ''
