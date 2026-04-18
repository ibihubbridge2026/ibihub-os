from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('documents', '0003_document_payment_modality'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='frozen_data',
            field=models.JSONField(blank=True, null=True, verbose_name='Données figées (audit PDF)'),
        ),
        migrations.AddField(
            model_name='document',
            name='signature_image',
            field=models.TextField(blank=True, help_text='Image PNG Base64 (data URL ou brut), pad de signature.', verbose_name='Signature (image Base64)'),
        ),
    ]
