from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('chat', '0002_ai_models_and_seeds'),
    ]

    operations = [
        migrations.AddField(
            model_name='apisettings',
            name='system_prompt',
            field=models.TextField(blank=True, default=''),
        ),
    ]
