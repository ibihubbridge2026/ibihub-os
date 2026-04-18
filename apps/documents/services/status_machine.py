"""Transitions de statut contrôlées (machine d'état)."""

from __future__ import annotations

from apps.documents.models import Document, DocumentKind, DocumentStatus


class StatusTransitionError(Exception):
    def __init__(self, message: str, code: str = 'invalid_transition'):
        super().__init__(message)
        self.code = code
        self.message = message


def assert_can_mark_paid(document: Document) -> None:
    if document.kind not in (DocumentKind.INVOICE, DocumentKind.PURCHASE_ORDER):
        raise StatusTransitionError('Seuls les factures et bons de commande peuvent être marqués payés.', code='kind')
    if document.status in (DocumentStatus.PAID, DocumentStatus.ARCHIVED):
        raise StatusTransitionError('Ce document ne peut plus être marqué payé.', code='status')
    allowed = {
        DocumentStatus.DRAFT,
        DocumentStatus.SENT,
        DocumentStatus.ACCEPTED,
    }
    if document.kind == DocumentKind.PURCHASE_ORDER:
        allowed.add(DocumentStatus.SIGNED)
    if document.status not in allowed:
        raise StatusTransitionError('Statut incompatible pour « marquer comme payé ».', code='status')


def assert_can_mark_signed(document: Document) -> None:
    if document.kind not in (
        DocumentKind.SERVICE_CONTRACT,
        DocumentKind.PARTNERSHIP,
        DocumentKind.PURCHASE_ORDER,
    ):
        raise StatusTransitionError('Ce type de document ne prend pas en charge la signature électronique ici.', code='kind')
    if document.status in (DocumentStatus.PAID, DocumentStatus.SIGNED, DocumentStatus.ARCHIVED):
        raise StatusTransitionError('Document déjà signé, payé ou archivé.', code='status')
    if document.status not in (DocumentStatus.DRAFT, DocumentStatus.SENT):
        raise StatusTransitionError('Statut incompatible pour « marquer comme signé ».', code='status')


def coerce_save_status_from_payload(document: Document | None, requested: str) -> str:
    """
    Le builder ne peut pas imposer PAID / SIGNED (réservé aux actions dédiées + snapshot).
    """
    if requested in (DocumentStatus.PAID, DocumentStatus.SIGNED):
        if document is None:
            return DocumentStatus.DRAFT
        return document.status
    return requested
