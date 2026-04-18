"""Verrouillage des documents pour audit / finance."""

from apps.documents.models import DocumentStatus

IMMUTABLE_STATUSES = frozenset(
    {
        DocumentStatus.PAID,
        DocumentStatus.SIGNED,
    }
)


def is_document_locked(document) -> bool:
    return document.status in IMMUTABLE_STATUSES


def assert_document_editable(document) -> None:
    """Lève PermissionError si le document ne doit plus être modifié."""
    if is_document_locked(document):
        raise PermissionError('Ce document est verrouillé (payé ou signé) et ne peut plus être modifié.')
