"""Envoi d’e-mails aux partenaires (document PDF en pièce jointe)."""

from __future__ import annotations

from typing import Literal

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

from apps.documents.models import Document
from apps.documents.services.pdf import render_document_pdf_bytes

EmailMode = Literal['manual', 'reminder']


def _partner_email(document: Document) -> str:
    email = (document.partner.email or '').strip()
    if not email:
        raise ValueError('Le partenaire n’a pas d’adresse e-mail renseignée.')
    return email


def build_document_email_message(document: Document, *, mode: EmailMode) -> tuple[str, str, str, bytes]:
    """
    Prépare sujet, corps texte, corps HTML et PDF.
    Le PDF utilise automatiquement frozen_data via render_document_pdf_bytes.
    """
    pdf_bytes = render_document_pdf_bytes(document)
    link = f'{settings.BRIDGE_PUBLIC_BASE_URL}/documents/{document.pk}/html/'
    ctx = {
        'document': document,
        'partner': document.partner,
        'link': link,
        'due_date': document.due_date,
        'is_manual_send': mode == 'manual',
    }
    if mode == 'manual':
        subject = f'[ibihub Bridge] {document.get_kind_display()} — {document.number}'
    else:
        subject = f'[ibihub Bridge] Rappel — facture {document.number} en attente de règlement'
    text_body = render_to_string('documents/emails/reminder_invoice.txt', ctx)
    html_body = render_to_string('documents/emails/reminder_invoice.html', ctx)
    return subject, text_body, html_body, pdf_bytes


def send_document_to_partner(document: Document) -> None:
    """
    Envoie immédiatement le document au partenaire (e-mail + PDF).
    Met à jour ``last_sent_at`` (update SQL, sans passer par ``save()`` du modèle).

    :raises ValueError: e-mail partenaire manquant
    :raises Exception: erreur SMTP ou autre (propagée pour message utilisateur)
    """
    to_addr = _partner_email(document)
    subject, text_body, html_body, pdf_bytes = build_document_email_message(document, mode='manual')
    mail = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_addr],
    )
    mail.attach_alternative(html_body, 'text/html')
    mail.attach(f'{document.number}.pdf', pdf_bytes, 'application/pdf')
    mail.send(fail_silently=False)
    Document.objects.filter(pk=document.pk).update(
        last_sent_at=timezone.now(),
        updated_at=timezone.now(),
    )


def send_reminder_invoice_email(document: Document) -> None:
    """Relance facture (commande ``send_reminders``) — ne met pas à jour ``last_sent_at``."""
    to_addr = _partner_email(document)
    subject, text_body, html_body, pdf_bytes = build_document_email_message(document, mode='reminder')
    mail = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_addr],
    )
    mail.attach_alternative(html_body, 'text/html')
    mail.attach(f'{document.number}.pdf', pdf_bytes, 'application/pdf')
    mail.send(fail_silently=False)
