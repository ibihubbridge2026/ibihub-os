from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Partner(models.Model):
    """Client ou partenaire commercial."""

    name = models.CharField(_('Nom affiché'), max_length=255)
    legal_name = models.CharField(_('Raison sociale'), max_length=255, blank=True)
    email = models.EmailField(_('E-mail'), blank=True)
    phone = models.CharField(_('Téléphone'), max_length=64, blank=True)
    address = models.TextField(_('Adresse'), blank=True)
    city = models.CharField(_('Ville'), max_length=128, blank=True)
    zip_code = models.CharField(_('Code postal'), max_length=32, blank=True)
    country = models.CharField(_('Pays'), max_length=128, default='Bénin')
    logo = models.ImageField(_('Logo (optionnel)'), upload_to='partners/logos/', blank=True)
    notes = models.TextField(_('Notes internes'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('Partenaire')
        verbose_name_plural = _('Partenaires')

    def __str__(self):
        return self.name

    @property
    def billing_lines(self):
        lines = [self.name]
        if self.legal_name and self.legal_name != self.name:
            lines.append(self.legal_name)
        if self.address:
            lines.append(self.address)
        bits = ' '.join(filter(None, [self.zip_code or '', self.city or ''])).strip()
        if bits:
            lines.append(bits)
        if self.country:
            lines.append(self.country)
        if self.phone:
            lines.append(self.phone)
        if self.email:
            lines.append(self.email)
        return lines


class InteractionChannel(models.TextChoices):
    EMAIL = 'email', _('E-mail')
    CALL = 'call', _('Appel')
    MEETING = 'meeting', _('Réunion')
    VISIT = 'visit', _('Visite')
    OTHER = 'other', _('Autre')


class PartnerInteraction(models.Model):
    """Historique des interactions avec un partenaire."""

    partner = models.ForeignKey(
        Partner,
        related_name='interactions',
        on_delete=models.CASCADE,
    )
    occurred_at = models.DateTimeField(_('Date'))
    channel = models.CharField(
        _('Canal'),
        max_length=32,
        choices=InteractionChannel.choices,
        default=InteractionChannel.OTHER,
    )
    summary = models.CharField(_('Résumé'), max_length=255)
    details = models.TextField(_('Détails'), blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='partner_interactions',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-occurred_at']
        verbose_name = _('Interaction')
        verbose_name_plural = _('Interactions')

    def __str__(self):
        return f'{self.partner} — {self.summary}'
