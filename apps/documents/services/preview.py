"""Construction de contexte pour prévisualisation HTML (brouillon JSON)."""

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from django.conf import settings

from apps.documents.models import CompanyConfig, DocumentKind, DocumentStatus, PaymentModality
from apps.documents.services.totals import compute_totals_from_lines
from apps.partners.models import Partner


def draft_context_from_payload(payload: dict[str, Any], *, user, request=None) -> dict:
    """
    payload: JSON du builder (partner_id, lines, dates, kind, convention fields...).
    Retourne un contexte compatible avec les templates PDF/HTML de prévisualisation.
    """
    kind = payload.get('kind') or DocumentKind.INVOICE
    partner_id = payload.get('partner_id')
    partner = Partner.objects.filter(pk=partner_id).first() if partner_id else None
    if partner is None:
        partner = Partner(
            name=payload.get('partner_name') or 'Client (aperçu)',
            legal_name=payload.get('partner_legal_name') or '',
            address=payload.get('partner_address') or '',
            city=payload.get('partner_city') or '',
            zip_code=payload.get('partner_zip') or '',
            country=payload.get('partner_country') or 'Bénin',
            phone=payload.get('partner_phone') or '',
            email=payload.get('partner_email') or '',
        )

    lines_raw = payload.get('lines') or []
    lines_dicts = []
    for i, row in enumerate(lines_raw):
        lines_dicts.append(
            {
                'position': i,
                'reference': row.get('reference') or '',
                'designation': row.get('designation') or '—',
                'quantity': _dec(row.get('quantity'), '1'),
                'unit_price': _dec(row.get('unit_price'), '0'),
            }
        )

    issue = _parse_date(payload.get('issue_date')) or date.today()
    discount = _dec(payload.get('discount_percent'), '0')
    vat = _dec(payload.get('vat_rate'), '18')

    totals = compute_totals_from_lines(lines_dicts, discount, vat)

    class _Line:
        def __init__(self, d):
            self.reference = d['reference']
            self.designation = d['designation']
            self.quantity = d['quantity']
            self.unit_price = d['unit_price']

        @property
        def line_net(self):
            return (self.quantity * self.unit_price).quantize(Decimal('0.01'))

    line_objs = [_Line(d) for d in lines_dicts]

    class _Doc:
        payment_modality = PaymentModality.BANK

        def get_payment_modality_display(self):
            return dict(PaymentModality.choices).get(self.payment_modality, PaymentModality.BANK.label)

    doc = _Doc()
    doc.kind = kind
    doc.partner = partner
    doc.number = payload.get('number') or 'APERÇU'
    doc.status = DocumentStatus.DRAFT
    doc.issue_date = issue
    doc.due_date = _parse_date(payload.get('due_date'))
    doc.delivery_date = _parse_date(payload.get('delivery_date'))
    doc.discount_percent = discount
    doc.vat_rate = vat
    doc.payment_terms = payload.get('payment_terms') or ''
    doc.delivery_terms = payload.get('delivery_terms') or ''
    _pm = payload.get('payment_modality') or PaymentModality.BANK
    doc.payment_modality = _pm if _pm in {c.value for c in PaymentModality} else PaymentModality.BANK
    doc.bank_details = payload.get('bank_details') or ''
    doc.closing_message = payload.get('closing_message') or 'Merci pour votre confiance !'
    doc.convention_title = payload.get('convention_title') or _default_title_for_kind(kind)
    doc.convention_place = payload.get('convention_place') or 'Cotonou, Bénin'
    doc.convention_articles = payload.get('convention_articles') or _default_articles_for_kind(kind)
    doc.internal_notes = ''
    doc.created_by = user if getattr(user, 'is_authenticated', False) else None
    doc.signature_image = (payload.get('signature_image') or '')[:1_500_000]

    company = CompanyConfig.get_solo()
    logo_path = Path(settings.BASE_DIR) / 'static' / 'branding' / 'ibihub-logo.png'
    logo_uri = logo_path.as_uri() if logo_path.exists() else ''
    out = {
        'doc': doc,
        'company': company,
        'partner': partner,
        'lines': line_objs,
        'totals': totals,
        'for_pdf': False,
        'logo_uri': logo_uri,
        'signature_image': doc.signature_image,
    }
    return finalize_preview_context(out, request=request)


def finalize_preview_context(out: dict, *, request=None) -> dict:
    from apps.documents.services.pdf_context import enrich_pdf_template_context

    enrich_pdf_template_context(None, out, for_pdf=False, request=request)
    return out


def _default_title_for_kind(kind: str) -> str:
    if kind == DocumentKind.PARTNERSHIP:
        return 'CONVENTION DE PARTENARIAT'
    return 'CONTRAT DE PRESTATION DE SERVICES'


def _default_articles_for_kind(kind: str):
    if kind == DocumentKind.PARTNERSHIP:
        return default_partnership_letter_articles()
    if kind == DocumentKind.SERVICE_CONTRACT:
        return default_service_contract_eight_articles()
    return []


def default_partnership_letter_articles():
    return [
        {
            'title': 'Objet',
            'body': 'La présente convention définit les modalités du partenariat entre les soussignés, dans le respect des lois en vigueur.',
        },
        {
            'title': 'Engagements',
            'body': 'Chaque partie s’engage à coopérer de bonne foi, à partager les informations utiles à la réalisation des objectifs communs et à respecter les délais convenus.',
        },
        {
            'title': 'Durée',
            'body': 'La présente convention prend effet à la date de signature et demeure valable pour la durée fixée d’un commun accord, sauf dénonciation conformément aux clauses ci-après.',
        },
        {
            'title': 'Modalités financières',
            'body': 'Les modalités financières (honoraires, coûts partagés, facturation) sont précisées dans les annexes ou conventions d’exécution signées par les parties.',
        },
        {
            'title': 'Propriété intellectuelle',
            'body': 'Chaque partie conserve la propriété de ses actifs intellectuels préexistants. Les créations communes feront l’objet d’un accord de propriété ou de licence écrit.',
        },
        {
            'title': 'Confidentialité',
            'body': 'Les informations confidentielles échangées dans le cadre du partenariat ne pourront être divulguées à des tiers sans accord préalable écrit.',
        },
    ]


def default_service_contract_eight_articles():
    return [
        {
            'title': 'Objet du contrat',
            'body': 'Le présent contrat a pour objet la définition des conditions dans lesquelles le Prestataire exécute les prestations demandées par le Client.',
        },
        {'title': 'Durée', 'body': 'Le contrat prend effet à la date de signature et demeure en vigueur pour la durée convenue entre les parties.'},
        {
            'title': 'Obligations du prestataire',
            'body': 'Le Prestataire exécute les prestations avec diligence, conformément aux règles de l’art et aux délais convenus.',
        },
        {
            'title': 'Obligations du client',
            'body': 'Le Client fournit les informations et moyens nécessaires et procède aux paiements aux échéances prévues.',
        },
        {'title': 'Rémunération', 'body': 'La rémunération est celle indiquée dans la proposition commerciale ou le devis accepté par le Client.'},
        {
            'title': 'Confidentialité',
            'body': 'Les parties s’engagent à garder confidentielles les informations échangées dans le cadre de l’exécution du contrat.',
        },
        {
            'title': 'Résiliation',
            'body': 'Chaque partie peut résilier le contrat moyennant préavis écrit, sauf faute grave d’une des parties.',
        },
        {'title': 'Litiges', 'body': 'Tout différend sera soumis aux tribunaux compétents de Cotonou, Bénin.'},
    ]


def default_convention_articles():
    return [
        {
            'title': 'Objet du contrat',
            'body': 'Le présent contrat a pour objet la définition des conditions dans lesquelles le Prestataire '
            'exécute les prestations demandées par le Client, conformément au devis et annexes éventuelles.',
        },
        {
            'title': 'Durée',
            'body': 'Le contrat prend effet à la date de signature et demeure en vigueur pour la durée convenue, '
            'renouvelable selon accord écrit des parties.',
        },
        {
            'title': 'Obligations du prestataire',
            'body': 'Le Prestataire s’engage à exécuter les prestations avec diligence, dans le respect des règles '
            'de l’art et des délais convenus.',
        },
        {
            'title': 'Obligations du client',
            'body': 'Le Client fournit les informations et moyens nécessaires à la bonne exécution des prestations '
            'et procède aux paiements aux échéances prévues.',
        },
        {
            'title': 'Rémunération',
            'body': 'La rémunération est celle indiquée dans la proposition commerciale ou le bon de commande '
            'validé par le Client.',
        },
        {
            'title': 'Confidentialité',
            'body': 'Les parties s’engagent à garder confidentielles les informations échangées dans le cadre '
            'de l’exécution du contrat.',
        },
        {
            'title': 'Litiges',
            'body': 'Tout différend relatif au présent contrat sera soumis aux tribunaux compétents de Cotonou.',
        },
    ]


def _dec(value, default: str) -> Decimal:
    if value is None or value == '':
        return Decimal(default)
    return Decimal(str(value))


def _parse_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        y, m, d = str(value).split('-')
        return date(int(y), int(m), int(d))
    except Exception:
        return None
