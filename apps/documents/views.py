import json
from datetime import datetime
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic import ListView, TemplateView, UpdateView

from apps.core.mixins import StaffRequiredMixin
from apps.documents.forms import CompanyConfigForm
from apps.documents.models import (
    CompanyConfig,
    Document,
    DocumentKind,
    DocumentStatus,
    LineItem,
    PaymentModality,
)
from apps.documents.services.document_lock import assert_document_editable, is_document_locked
from apps.documents.services.partner_mail import send_document_to_partner
from apps.documents.services.pdf import build_document_context, render_document_pdf_bytes
from apps.documents.services.preview import (
    draft_context_from_payload,
    default_partnership_letter_articles,
    default_service_contract_eight_articles,
)
from apps.documents.services.save_validation import SaveValidationError, validate_and_normalize_lines
from apps.documents.services.snapshot import build_frozen_snapshot
from apps.documents.services.status_machine import (
    StatusTransitionError,
    assert_can_mark_paid,
    assert_can_mark_signed,
    coerce_save_status_from_payload,
)
from apps.documents.services.totals import compute_totals_for_document
from apps.partners.models import Partner


def _allowed_kinds():
    return {k for k, _ in DocumentKind.choices}


def _coerce_document_status(value):
    allowed = {k for k, _ in DocumentStatus.choices}
    if value in allowed:
        return value
    return DocumentStatus.DRAFT


def _coerce_payment_modality(value):
    allowed = {c.value for c in PaymentModality}
    if value in allowed:
        return value
    return PaymentModality.BANK


def _parse_date(value):
    if not value:
        return None
    if hasattr(value, 'year'):
        return value
    return datetime.strptime(str(value)[:10], '%Y-%m-%d').date()


def _preview_template(kind: str) -> str:
    return {
        DocumentKind.INVOICE: 'documents/pdf/facture_pro.html',
        DocumentKind.PURCHASE_ORDER: 'documents/pdf/bon_commande.html',
        DocumentKind.SERVICE_CONTRACT: 'documents/pdf/contrat_prestation.html',
        DocumentKind.PARTNERSHIP: 'documents/pdf/lettre_partenariat.html',
    }[kind]


def document_to_edit_dict(document: Document) -> dict:
    lines = [
        {
            'reference': line.reference or '',
            'designation': line.designation,
            'quantity': str(line.quantity),
            'unit_price': str(line.unit_price),
        }
        for line in document.lines.all()
    ]
    if not lines:
        lines = [{'reference': '', 'designation': '', 'quantity': '1', 'unit_price': '0'}]
    return {
        'document_id': document.pk,
        'kind': document.kind,
        'partner_id': str(document.partner_id),
        'issue_date': document.issue_date.isoformat(),
        'due_date': document.due_date.isoformat() if document.due_date else '',
        'delivery_date': document.delivery_date.isoformat() if document.delivery_date else '',
        'discount_percent': str(document.discount_percent),
        'vat_rate': str(document.vat_rate),
        'payment_terms': document.payment_terms or '',
        'delivery_terms': document.delivery_terms or '',
        'payment_modality': document.payment_modality or PaymentModality.BANK,
        'bank_details': document.bank_details or '',
        'closing_message': document.closing_message or 'Merci pour votre confiance !',
        'convention_title': document.convention_title or '',
        'convention_place': document.convention_place or 'Cotonou, Bénin',
        'convention_articles': document.convention_articles or [],
        'lines': lines,
        'status': document.status,
        'signature_image': document.signature_image or '',
        'locked': is_document_locked(document),
    }


class BridgeLoginView(LoginView):
    template_name = 'ibihub/registration/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse('documents:dashboard')


@method_decorator(ensure_csrf_cookie, name='dispatch')
class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = 'ibihub/dashboard_view.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = Document.objects.select_related('partner').exclude(status=DocumentStatus.ARCHIVED)
        ctx['recent_documents'] = qs.order_by('-issue_date', '-id')[:10]
        invoices = Document.objects.filter(kind=DocumentKind.INVOICE).exclude(status=DocumentStatus.ARCHIVED)
        revenue = Decimal('0')
        for inv in invoices.filter(status=DocumentStatus.PAID):
            fd = inv.frozen_data or {}
            t = fd.get('totals', {}).get('total_ttc') if isinstance(fd, dict) else None
            if t is not None:
                revenue += Decimal(str(t))
            else:
                revenue += compute_totals_for_document(inv).total_ttc
        ctx['revenue_ttc'] = revenue
        ctx['documents_total'] = Document.objects.exclude(status=DocumentStatus.ARCHIVED).count()
        return ctx


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CreateDocumentHubView(StaffRequiredMixin, TemplateView):
    template_name = 'ibihub/create_documents.html'


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CompanyConfigUpdateView(StaffRequiredMixin, UpdateView):
    model = CompanyConfig
    form_class = CompanyConfigForm
    template_name = 'ibihub/company_settings.html'
    success_url = reverse_lazy('documents:company-settings')

    def get_object(self, queryset=None):
        return CompanyConfig.get_solo()

    def form_valid(self, form):
        messages.success(self.request, 'Configuration enregistrée.')
        return super().form_valid(form)


def _builder_context_for_kind(kind: str):
    ctx = {}
    ctx['document_kind'] = kind
    ctx['partners'] = Partner.objects.all().order_by('name')
    ctx['default_lines'] = [
        {'reference': '', 'designation': 'Développement application web', 'quantity': '1', 'unit_price': '0'},
    ]
    if kind == DocumentKind.PARTNERSHIP:
        ctx['default_convention_articles'] = default_partnership_letter_articles()
    elif kind == DocumentKind.SERVICE_CONTRACT:
        ctx['default_convention_articles'] = default_service_contract_eight_articles()
    else:
        ctx['default_convention_articles'] = []
    return ctx


@method_decorator(ensure_csrf_cookie, name='dispatch')
class DocumentBuilderView(StaffRequiredMixin, TemplateView):
    template_name = 'documents/builders/document_builder.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        kind = self.kwargs['kind']
        if kind not in _allowed_kinds():
            from django.http import Http404

            raise Http404()
        ctx['document_locked'] = False
        ctx.update(_builder_context_for_kind(kind))
        ctx['edit_payload'] = None
        return ctx


@method_decorator(ensure_csrf_cookie, name='dispatch')
class DocumentEditView(StaffRequiredMixin, TemplateView):
    template_name = 'documents/builders/document_builder.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        document = get_object_or_404(
            Document.objects.prefetch_related('lines').select_related('partner'),
            pk=self.kwargs['pk'],
        )
        if document.status == DocumentStatus.ARCHIVED:
            from django.http import Http404

            raise Http404()
        kind = document.kind
        ctx['document_locked'] = is_document_locked(document)
        ctx.update(_builder_context_for_kind(kind))
        ctx['document_kind'] = kind
        ctx['default_lines'] = [l for l in document_to_edit_dict(document)['lines']]
        arts = document.convention_articles or []
        if kind in (DocumentKind.PARTNERSHIP, DocumentKind.SERVICE_CONTRACT):
            ctx['default_convention_articles'] = arts if arts else _builder_context_for_kind(kind)['default_convention_articles']
        else:
            ctx['default_convention_articles'] = []
        ctx['edit_payload'] = document_to_edit_dict(document)
        return ctx


@method_decorator(ensure_csrf_cookie, name='dispatch')
class DocumentListView(StaffRequiredMixin, ListView):
    model = Document
    template_name = 'ibihub/document_list.html'
    context_object_name = 'documents'
    paginate_by = 10

    def get_queryset(self):
        qs = Document.objects.select_related('partner').order_by('-issue_date', '-id')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(number__icontains=q) | Q(partner__name__icontains=q))
        partner_id = self.request.GET.get('partner')
        if partner_id:
            qs = qs.filter(partner_id=partner_id)
        kind = self.request.GET.get('kind')
        if kind in _allowed_kinds():
            qs = qs.filter(kind=kind)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['partners'] = Partner.objects.all().order_by('name')
        ctx['document_kinds'] = DocumentKind.choices
        ctx['filter_partner'] = self.request.GET.get('partner', '')
        ctx['filter_kind'] = self.request.GET.get('kind', '')
        ctx['filter_q'] = self.request.GET.get('q', '')
        qd = self.request.GET.copy()
        qd.pop('page', None)
        ctx['filter_query'] = qd.urlencode()
        return ctx


class DocumentArchiveView(StaffRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        document = get_object_or_404(Document, pk=pk)
        document.status = DocumentStatus.ARCHIVED
        document.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Document {document.number} archivé.')
        return redirect('documents:document-list')


class DocumentPreviewHtmlView(StaffRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        try:
            payload = json.loads(request.body.decode())
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON invalide'}, status=400)
        kind = payload.get('kind')
        if kind not in _allowed_kinds():
            return JsonResponse({'error': 'Type inconnu'}, status=400)
        body = {k: v for k, v in payload.items() if k != 'document_id'}
        context = draft_context_from_payload(body, user=request.user, request=request)
        html = render_to_string(_preview_template(kind), context, request=request)
        return HttpResponse(html)


_MAX_SIGNATURE_LEN = 1_500_000


class DocumentSaveView(StaffRequiredMixin, View):
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        try:
            payload = json.loads(request.body.decode())
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON invalide', 'code': 'invalid_json'}, status=400)
        kind = payload.get('kind')
        if kind not in _allowed_kinds():
            return JsonResponse({'error': 'Type inconnu', 'code': 'invalid_kind'}, status=400)
        partner = get_object_or_404(Partner, pk=payload.get('partner_id'))

        from django.utils import timezone

        try:
            normalized_lines, _server_totals = validate_and_normalize_lines(payload, kind=kind)
        except SaveValidationError as e:
            return JsonResponse({'error': e.message, 'code': e.code}, status=400)

        sig_raw = (payload.get('signature_image') or '').strip()
        if len(sig_raw) > _MAX_SIGNATURE_LEN:
            return JsonResponse(
                {'error': 'Signature trop volumineuse (max. ~1,5 Mo en Base64).', 'code': 'signature_too_large'},
                status=400,
            )

        doc_id = payload.get('document_id')
        if doc_id:
            document = get_object_or_404(Document, pk=doc_id)
            if document.kind != kind:
                return JsonResponse({'error': 'Le type de document ne correspond pas.', 'code': 'kind_mismatch'}, status=400)
            if document.status == DocumentStatus.ARCHIVED:
                return JsonResponse({'error': 'Document archivé, non modifiable.', 'code': 'archived'}, status=400)
            try:
                assert_document_editable(document)
            except PermissionError:
                return JsonResponse(
                    {
                        'error': 'Document verrouillé (payé ou signé) : modification interdite.',
                        'code': 'document_locked',
                    },
                    status=403,
                )
            document.partner = partner
            document.issue_date = _parse_date(payload.get('issue_date')) or timezone.localdate()
            document.due_date = _parse_date(payload.get('due_date'))
            document.delivery_date = _parse_date(payload.get('delivery_date'))
            document.discount_percent = Decimal(str(payload.get('discount_percent') or '0'))
            document.vat_rate = Decimal(str(payload.get('vat_rate') or '18'))
            document.payment_terms = payload.get('payment_terms') or ''
            document.delivery_terms = payload.get('delivery_terms') or ''
            document.payment_modality = _coerce_payment_modality(payload.get('payment_modality'))
            document.bank_details = payload.get('bank_details') or ''
            document.closing_message = payload.get('closing_message') or 'Merci pour votre confiance !'
            document.convention_title = payload.get('convention_title') or ''
            document.convention_place = payload.get('convention_place') or 'Cotonou, Bénin'
            document.convention_articles = payload.get('convention_articles') or []
            coerced = coerce_save_status_from_payload(document, _coerce_document_status(payload.get('status')))
            document.status = coerced
            document.signature_image = sig_raw
            try:
                document.save()
            except ValidationError as e:
                msg = e.messages[0] if getattr(e, 'messages', None) else str(e)
                return JsonResponse({'error': msg, 'code': 'immutable'}, status=400)
            doc = document
            msg = 'Document mis à jour.'
        else:
            coerced = coerce_save_status_from_payload(None, _coerce_document_status(payload.get('status')))
            doc = Document(
                kind=kind,
                partner=partner,
                issue_date=_parse_date(payload.get('issue_date')) or timezone.localdate(),
                due_date=_parse_date(payload.get('due_date')),
                delivery_date=_parse_date(payload.get('delivery_date')),
                discount_percent=Decimal(str(payload.get('discount_percent') or '0')),
                vat_rate=Decimal(str(payload.get('vat_rate') or '18')),
                payment_terms=payload.get('payment_terms') or '',
                delivery_terms=payload.get('delivery_terms') or '',
                payment_modality=_coerce_payment_modality(payload.get('payment_modality')),
                bank_details=payload.get('bank_details') or '',
                closing_message=payload.get('closing_message') or 'Merci pour votre confiance !',
                convention_title=payload.get('convention_title') or '',
                convention_place=payload.get('convention_place') or 'Cotonou, Bénin',
                convention_articles=payload.get('convention_articles') or [],
                status=coerced,
                signature_image=sig_raw,
                created_by=request.user,
            )
            try:
                doc.save()
            except ValidationError as e:
                msg = e.messages[0] if getattr(e, 'messages', None) else str(e)
                return JsonResponse({'error': msg, 'code': 'immutable'}, status=400)
            msg = 'Document créé.'

        LineItem.objects.filter(document=doc).delete()
        for index, row in enumerate(normalized_lines):
            LineItem.objects.create(
                document=doc,
                position=index,
                reference=row.get('reference') or '',
                designation=row.get('designation') or '—',
                quantity=Decimal(str(row.get('quantity'))),
                unit_price=Decimal(str(row.get('unit_price'))),
            )

        messages.success(request, msg)
        return JsonResponse(
            {
                'ok': True,
                'id': doc.id,
                'number': doc.number,
                'redirect_url': reverse('documents:document-list'),
            }
        )


class DocumentActionView(StaffRequiredMixin, View):
    """Transitions métier (paiement, signature) avec snapshot figé."""

    def post(self, request, pk, *args, **kwargs):
        document = get_object_or_404(Document.objects.select_related('partner'), pk=pk)
        action = (request.POST.get('action') or '').strip()

        if action == 'mark_paid':
            try:
                assert_can_mark_paid(document)
            except StatusTransitionError as e:
                messages.error(request, e.message)
                return redirect('documents:document-list')
            document.status = DocumentStatus.PAID
            document.frozen_data = build_frozen_snapshot(document)
            try:
                document.save(update_fields=['status', 'frozen_data', 'updated_at'])
            except ValidationError as e:
                messages.error(request, e.messages[0] if e.messages else str(e))
                return redirect('documents:document-list')
            messages.success(request, f'Document {document.number} marqué comme payé et figé pour audit.')
            return redirect('documents:document-list')

        if action == 'mark_signed':
            try:
                assert_can_mark_signed(document)
            except StatusTransitionError as e:
                messages.error(request, e.message)
                return redirect('documents:document-list')
            if not (document.signature_image or '').strip():
                messages.error(request, 'Ajoutez une signature dans le document avant de marquer comme signé.')
                return redirect('documents:document-edit', pk=document.pk)
            document.status = DocumentStatus.SIGNED
            document.frozen_data = build_frozen_snapshot(document)
            try:
                document.save(update_fields=['status', 'frozen_data', 'updated_at'])
            except ValidationError as e:
                messages.error(request, e.messages[0] if e.messages else str(e))
                return redirect('documents:document-list')
            messages.success(request, f'Document {document.number} marqué comme signé et figé.')
            return redirect('documents:document-list')

        messages.error(request, 'Action non reconnue.')
        return redirect('documents:document-list')


class DocumentSendEmailView(StaffRequiredMixin, View):
    """Envoie immédiatement le PDF du document au partenaire par e-mail."""

    def post(self, request, pk, *args, **kwargs):
        document = get_object_or_404(Document.objects.select_related('partner'), pk=pk)
        allowed_statuses = {
            DocumentStatus.SENT,
            DocumentStatus.SIGNED,
            DocumentStatus.PAID,
        }
        if document.status not in allowed_statuses:
            messages.error(
                request,
                'L’envoi par e-mail n’est disponible que pour les documents au statut Envoyé, Signé ou Payé.',
            )
            return redirect('documents:document-list')
        try:
            send_document_to_partner(document)
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(
                request,
                'Impossible d’envoyer l’e-mail. Vérifiez que le serveur SMTP est joignable '
                '(ex. MailDev actif sur le port 1025) et que l’adresse du partenaire est valide. '
                f'Détail technique : {e}',
            )
        else:
            messages.success(
                request,
                f"L'e-mail a été envoyé avec succès au partenaire {document.partner.name}.",
            )
        return redirect('documents:document-list')


class DocumentPdfView(StaffRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        document = get_object_or_404(Document.objects.select_related('partner'), pk=pk)
        pdf = render_document_pdf_bytes(document, request=request)
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{document.number}.pdf"'
        return response


class DocumentDetailPreviewView(StaffRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        document = get_object_or_404(Document.objects.select_related('partner'), pk=pk)
        context = build_document_context(document, for_pdf=False)
        html = render_to_string(_preview_template(document.kind), context, request=request)
        return HttpResponse(html)


def home_redirect(request):
    if request.user.is_authenticated:
        return redirect('documents:dashboard')
    return redirect('documents:login')
