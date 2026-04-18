"""Relances automatiques pour factures en retard (statut Envoyé)."""

from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.documents.models import Document, DocumentKind, DocumentStatus
from apps.documents.services.partner_mail import send_reminder_invoice_email


class Command(BaseCommand):
    help = (
        'Envoie un rappel aux partenaires pour les factures au statut « Envoyé » '
        'dont la date d’échéance est dépassée depuis plus de 7 jours.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Liste les factures concernées sans envoyer d’e-mail.',
        )

    def handle(self, *args, **options):
        today = timezone.localdate()
        cutoff = today - timedelta(days=7)
        qs = (
            Document.objects.filter(
                kind=DocumentKind.INVOICE,
                status=DocumentStatus.SENT,
                due_date__isnull=False,
                due_date__lt=cutoff,
            )
            .select_related('partner')
        )
        dry = options['dry_run']
        count = 0
        for doc in qs:
            email = (doc.partner.email or '').strip()
            if not email:
                self.stdout.write(self.style.WARNING(f'{doc.number}: pas d’e-mail partenaire, ignoré.'))
                continue
            if dry:
                self.stdout.write(f'[dry-run] {doc.number} → {email}')
                count += 1
                continue
            send_reminder_invoice_email(doc)
            count += 1
            self.stdout.write(self.style.SUCCESS(f'Rappel envoyé : {doc.number} → {email}'))

        self.stdout.write(self.style.NOTICE(f'Terminé — {count} document(s) traité(s).'))
