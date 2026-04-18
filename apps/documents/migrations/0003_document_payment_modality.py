from django.db import migrations, models


def modality_from_legacy_payment_method(apps, schema_editor):
    Document = apps.get_model('documents', 'Document')
    for d in Document.objects.all():
        raw = (getattr(d, 'payment_method', '') or '').lower()
        if 'flooz' in raw or 'moov' in raw:
            d.payment_modality = 'moov_flooz'
        elif 'mobile' in raw or 'momo' in raw or 'mtn' in raw or 'orange' in raw:
            d.payment_modality = 'mobile_money'
        else:
            d.payment_modality = 'bank'
        d.save(update_fields=['payment_modality'])


class Migration(migrations.Migration):
    dependencies = [
        ('documents', '0002_document_kind_partnership_and_signed'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='payment_modality',
            field=models.CharField(
                choices=[
                    ('bank', 'Compte bancaire (virement)'),
                    ('mobile_money', 'Mobile Money'),
                    ('moov_flooz', 'Moov Money / Flooz'),
                ],
                default='bank',
                max_length=32,
                verbose_name='Modalité de paiement',
            ),
        ),
        migrations.RunPython(modality_from_legacy_payment_method, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='document',
            name='payment_method',
        ),
    ]
