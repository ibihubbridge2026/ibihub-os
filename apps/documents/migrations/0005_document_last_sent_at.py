from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('documents', '0004_document_frozen_signature'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='last_sent_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Dernier envoi au partenaire'),
        ),
    ]
