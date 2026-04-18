from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class CompanyConfig(models.Model):
    """Paramètres société (singleton logique pk=1)."""

    legal_name = models.CharField(_('Raison sociale'), max_length=255, default='ibihub Bridge SARL')
    trading_name = models.CharField(_('Nom commercial'), max_length=255, default='ibihub Bridge')
    slogan = models.CharField(_('Slogan'), max_length=255, blank=True, default='Connecting Innovation Across the world')
    logo = models.ImageField(_('Logo'), upload_to='company/', blank=True)
    address = models.TextField(_('Adresse'), blank=True, default='Cotonou')
    city = models.CharField(_('Ville'), max_length=128, default='Cotonou')
    country = models.CharField(_('Pays'), max_length=128, default='Bénin')
    phone = models.CharField(_('Téléphone'), max_length=64, blank=True)
    email = models.EmailField(_('E-mail'), blank=True)
    website = models.URLField(_('Site web'), blank=True)
    iban = models.CharField(_('IBAN'), max_length=64, blank=True)
    bic = models.CharField(_('BIC'), max_length=32, blank=True)
    capital_social = models.CharField(_('Capital social'), max_length=128, blank=True)
    legal_mentions = models.TextField(_('Mentions légales (pied de page)'), blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Configuration société')
        verbose_name_plural = _('Configurations société')

    def __str__(self):
        return self.trading_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                'legal_name': 'ibihub Bridge SARL',
                'trading_name': 'ibihub Bridge',
            },
        )
        return obj


class DocumentKind(models.TextChoices):
    INVOICE = 'invoice', _('Facture')
    PURCHASE_ORDER = 'purchase_order', _('Bon de commande')
    SERVICE_CONTRACT = 'service_contract', _('Convention de prestation')
    PARTNERSHIP = 'partnership', _('Convention de partenariat')


class PaymentModality(models.TextChoices):
    """Modalité de règlement (facture / documents avec paiement)."""

    BANK = 'bank', _('Compte bancaire (virement)')
    MOBILE_MONEY = 'mobile_money', _('Mobile Money')
    MOOV_FLOOZ = 'moov_flooz', _('Moov Money / Flooz')


class DocumentStatus(models.TextChoices):
    DRAFT = 'draft', _('Draft')
    SENT = 'sent', _('Sent')
    SIGNED = 'signed', _('Signed')
    ACCEPTED = 'accepted', _('Accepté')
    PAID = 'paid', _('Paid')
    ARCHIVED = 'archived', _('Archivé')


class Document(models.Model):
    """
    Document commercial polymorphe : facture, bon de commande ou convention.
    Les champs spécifiques peuvent rester vides selon le type.
    """

    kind = models.CharField(_('Type'), max_length=32, choices=DocumentKind.choices)
    partner = models.ForeignKey(
        'partners.Partner',
        on_delete=models.PROTECT,
        related_name='documents',
    )
    number = models.CharField(_('Numéro'), max_length=64, unique=True, blank=True)
    status = models.CharField(
        _('Statut'),
        max_length=32,
        choices=DocumentStatus.choices,
        default=DocumentStatus.DRAFT,
    )
    issue_date = models.DateField(_('Date d\'émission'), default=timezone.localdate)
    due_date = models.DateField(_('Échéance'), null=True, blank=True)
    delivery_date = models.DateField(_('Date de livraison'), null=True, blank=True)
    discount_percent = models.DecimalField(
        _('Remise (%)'),
        max_digits=5,
        decimal_places=2,
        default=Decimal('0'),
    )
    vat_rate = models.DecimalField(
        _('TVA (%)'),
        max_digits=5,
        decimal_places=2,
        default=Decimal('18'),
    )
    payment_terms = models.TextField(_('Conditions de paiement'), blank=True)
    delivery_terms = models.TextField(_('Conditions de livraison'), blank=True)
    payment_modality = models.CharField(
        _('Modalité de paiement'),
        max_length=32,
        choices=PaymentModality.choices,
        default=PaymentModality.BANK,
    )
    bank_details = models.TextField(_('Coordonnées bancaires'), blank=True)
    closing_message = models.CharField(
        _('Message de clôture'),
        max_length=255,
        blank=True,
        default='Merci pour votre confiance !',
    )
    convention_title = models.CharField(_('Titre convention'), max_length=255, blank=True)
    convention_place = models.CharField(_('Lieu (signature)'), max_length=128, blank=True, default='Cotonou, Bénin')
    convention_articles = models.JSONField(_('Articles (convention)'), default=list, blank=True)
    extra_fields = models.JSONField(default=dict, blank=True)
    frozen_data = models.JSONField(_('Données figées (audit PDF)'), null=True, blank=True)
    signature_image = models.TextField(
        _('Signature (image Base64)'),
        blank=True,
        help_text=_('Image PNG Base64 (data URL ou brut), pad de signature.'),
    )
    internal_notes = models.TextField(_('Notes internes'), blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='authored_documents',
    )
    last_sent_at = models.DateTimeField(_('Dernier envoi au partenaire'), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-issue_date', '-id']
        verbose_name = _('Document')
        verbose_name_plural = _('Documents')

    def __str__(self):
        return f'{self.get_kind_display()} {self.number or "—"}'

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = self._allocate_number()
        super().save(*args, **kwargs)

    def _allocate_number(self) -> str:
        prefix = {
            DocumentKind.INVOICE: 'IBH',
            DocumentKind.PURCHASE_ORDER: 'BC',
            DocumentKind.SERVICE_CONTRACT: 'CONV',
            DocumentKind.PARTNERSHIP: 'CP',
        }.get(self.kind, 'DOC')
        year = self.issue_date.year if self.issue_date else timezone.localdate().year
        qs = Document.objects.filter(kind=self.kind, issue_date__year=year)
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        seq = qs.count() + 1
        return f'{prefix}-{year}-{seq:03d}'


class LineItem(models.Model):
    """Ligne article (facture ou bon de commande)."""

    document = models.ForeignKey(
        Document,
        related_name='lines',
        on_delete=models.CASCADE,
    )
    position = models.PositiveIntegerField(_('Ordre'), default=0)
    reference = models.CharField(_('Référence'), max_length=64, blank=True)
    designation = models.CharField(_('Désignation'), max_length=512)
    quantity = models.DecimalField(_('Quantité'), max_digits=14, decimal_places=3, default=Decimal('1'))
    unit_price = models.DecimalField(_('Prix unitaire (FCFA)'), max_digits=14, decimal_places=2, default=Decimal('0'))

    class Meta:
        ordering = ['position', 'id']
        verbose_name = _('Ligne')
        verbose_name_plural = _('Lignes')

    def __str__(self):
        return self.designation[:48]

    @property
    def line_net(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal('0.01'))
