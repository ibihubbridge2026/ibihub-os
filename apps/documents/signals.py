"""Intégrité des documents verrouillés (payé / signé)."""

from django.core.exceptions import ValidationError
from django.db.models.signals import pre_save
from django.dispatch import receiver

from apps.documents.models import Document, DocumentStatus
from apps.documents.services.document_lock import IMMUTABLE_STATUSES


def _field_values_equal(prev, instance, *, ignore: set[str]) -> bool:
    for field in prev._meta.concrete_fields:
        name = field.name
        if name in ignore:
            continue
        if getattr(prev, name) != getattr(instance, name):
            return False
    return True


@receiver(pre_save, sender=Document)
def guard_immutable_document(sender, instance: Document, **kwargs):
    """
    - Interdit toute modification d'un document « payé », sauf passage à « archivé ».
    - Interdit toute modification d'un document « signé », sauf archivage ou passage à « payé »
      (ex. bon de commande réglé après signature).
    - Interdit les régressions de statut (retour brouillon / envoyé).
    """
    if not instance.pk:
        return
    try:
        prev = Document.objects.get(pk=instance.pk)
    except Document.DoesNotExist:
        return
    if prev.status not in IMMUTABLE_STATUSES:
        return

    ignore_always = {'updated_at'}
    downgrade = {
        DocumentStatus.DRAFT,
        DocumentStatus.SENT,
        DocumentStatus.ACCEPTED,
    }

    if prev.status == DocumentStatus.PAID:
        if instance.status == DocumentStatus.ARCHIVED:
            if not _field_values_equal(prev, instance, ignore=ignore_always | {'status'}):
                raise ValidationError(
                    'Un document payé ne peut être archivé que sans autre modification.',
                    code='document_immutable',
                )
            return
        if instance.status != DocumentStatus.PAID:
            raise ValidationError(
                'Un document payé ne peut pas changer de statut (sauf archivage).',
                code='document_immutable_status',
            )
        if not _field_values_equal(prev, instance, ignore=ignore_always):
            raise ValidationError(
                'Un document payé est figé : aucune modification n’est autorisée.',
                code='document_immutable',
            )
        return

    # prev.status == SIGNED
    if instance.status in downgrade:
        raise ValidationError(
            'Un document signé ne peut pas revenir à un statut antérieur.',
            code='document_signed_regression',
        )
    if instance.status == DocumentStatus.PAID:
        if not _field_values_equal(prev, instance, ignore=ignore_always | {'status', 'frozen_data'}):
            raise ValidationError(
                'Lors du passage à « payé », seuls le statut et le snapshot figé peuvent être mis à jour.',
                code='document_immutable',
            )
        return
    if instance.status == DocumentStatus.ARCHIVED:
        if not _field_values_equal(prev, instance, ignore=ignore_always | {'status'}):
            raise ValidationError(
                'Un document signé ne peut être archivé que sans autre modification.',
                code='document_immutable',
            )
        return
    if instance.status == DocumentStatus.SIGNED:
        if not _field_values_equal(prev, instance, ignore=ignore_always):
            raise ValidationError(
                'Un document signé est figé : aucune modification n’est autorisée.',
                code='document_immutable',
            )
        return

    raise ValidationError(
        'Transition de statut non autorisée pour un document signé.',
        code='document_immutable_status',
    )
