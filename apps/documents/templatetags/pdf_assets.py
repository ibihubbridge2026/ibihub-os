"""Chemins d'assets : URL web (aperçu) ou URI fichier (WeasyPrint)."""

from pathlib import Path

from django import template
from django.conf import settings
from django.templatetags.static import static as django_static

register = template.Library()


@register.simple_tag(takes_context=True)
def pdf_asset(context, relative_path: str) -> str:
    """
    Même rôle que {% static %} pour le navigateur ; pour PDF (for_pdf=True)
    renvoie une URI file:// pointant vers STATIC pour WeasyPrint.
    """
    rel = relative_path.lstrip('/')
    if context.get('for_pdf'):
        p = Path(settings.BASE_DIR) / 'static' / rel
        return p.as_uri() if p.exists() else ''
    return django_static(rel)
