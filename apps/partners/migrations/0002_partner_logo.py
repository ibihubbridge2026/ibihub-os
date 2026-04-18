from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('partners', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='partner',
            name='logo',
            field=models.ImageField(blank=True, upload_to='partners/logos/', verbose_name='Logo (optionnel)'),
        ),
    ]
