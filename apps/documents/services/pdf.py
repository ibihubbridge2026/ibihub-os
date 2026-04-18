from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from weasyprint import HTML

from apps.documents.models import Document, DocumentKind
from apps.documents.services.frozen_render import build_context_from_frozen
from apps.documents.services.pdf_context import enrich_pdf_template_context
from apps.documents.services.totals import compute_totals_for_document


def _template_for_kind(kind: str) -> str:
    return {
        DocumentKind.INVOICE: 'documents/pdf/facture_pro.html',
        DocumentKind.PURCHASE_ORDER: 'documents/pdf/bon_commande.html',
        DocumentKind.SERVICE_CONTRACT: 'documents/pdf/contrat_prestation.html',
        DocumentKind.PARTNERSHIP: 'documents/pdf/lettre_partenariat.html',
    }[kind]


def _brand_logo_uri() -> str:
    path = Path(settings.BASE_DIR) / 'static' / 'branding' / 'ibihub-logo.png'
    return path.as_uri() if path.exists() else ''


def _company_logo_uri(company) -> str:
    return _brand_logo_uri()


def build_document_context(document: Document, *, for_pdf: bool = True) -> dict:
    from apps.documents.models import CompanyConfig

    frozen_ctx = build_context_from_frozen(document, for_pdf=for_pdf)
    if frozen_ctx:
        enrich_pdf_template_context(document, frozen_ctx, for_pdf=for_pdf, request=None)
        return frozen_ctx

    company = CompanyConfig.get_solo()
    totals = compute_totals_for_document(document)
    ctx = {
        'doc': document,
        'company': company,
        'partner': document.partner,
        'lines': list(document.lines.all()),
        'totals': totals,
        'for_pdf': for_pdf,
        'logo_uri': _company_logo_uri(company),
        'signature_image': (document.signature_image or '')[:1_500_000],
    }
    enrich_pdf_template_context(document, ctx, for_pdf=for_pdf, request=None)
    return ctx


def render_document_pdf_bytes(document: Document, request=None) -> bytes:
    template_name = _template_for_kind(document.kind)
    context = build_document_context(document, for_pdf=True)
    html_string = render_to_string(template_name, context, request=request)
    base_url = Path(settings.BASE_DIR).as_uri() + '/'
    return HTML(string=html_string, base_url=base_url).write_pdf()
