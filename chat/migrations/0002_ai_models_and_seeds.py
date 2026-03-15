from django.db import migrations, models
import django.db.models.deletion
import uuid


SEEDS = [
    # (display, model_string, reasoning, is_default, order, notes)
    ('Claude Opus 4.6',           'anthropic/claude-opus-4.6',              True,  True,  0,  'Paid · reasoning · most capable'),
    ('Claude Sonnet 4.5',         'anthropic/claude-sonnet-4-5',            False, False, 1,  'Paid · fast & smart'),
    ('Claude Haiku 3.5',          'anthropic/claude-haiku-3-5',             False, False, 2,  'Paid · fastest'),
    ('GPT-4o',                    'openai/gpt-4o',                          False, False, 3,  'Paid · OpenAI flagship'),
    ('NVIDIA Nemotron 3 Super',   'nvidia/nemotron-3-super-120b-a12b:free', False, False, 4,  'Free · fast MoE'),
    ('Llama 4 Maverick',          'meta-llama/llama-4-maverick:free',       False, False, 5,  'Free · Meta flagship'),
    ('Llama 3.3 70B',             'meta-llama/llama-3.3-70b-instruct:free', False, False, 6,  'Free · reliable'),
    ('DeepSeek R1',               'deepseek/deepseek-r1:free',              True,  False, 7,  'Free · reasoning'),
    ('DeepSeek V3',               'deepseek/deepseek-v3-base:free',         False, False, 8,  'Free · strong general'),
    ('OpenRouter Auto (Free)',    'openrouter/free',                        False, False, 9,  'Free · auto-picks best available free model'),
]


def seed(apps, schema_editor):
    AIModel = apps.get_model('chat', 'AIModel')
    for display, mstring, reasoning, is_def, order, notes in SEEDS:
        AIModel.objects.get_or_create(
            model_string=mstring,
            defaults=dict(
                display_name=display,
                supports_reasoning=reasoning,
                is_default=is_def,
                order=order,
                notes=notes,
            )
        )


class Migration(migrations.Migration):

    dependencies = [
        ('chat', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='AIModel',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('display_name', models.CharField(max_length=100)),
                ('model_string', models.CharField(max_length=200, unique=True)),
                ('supports_reasoning', models.BooleanField(default=False)),
                ('notes', models.CharField(blank=True, default='', max_length=300)),
                ('is_default', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('order', models.PositiveIntegerField(default=0)),
            ],
            options={'ordering': ['order', 'display_name']},
        ),
        migrations.RunPython(seed, migrations.RunPython.noop),
        migrations.AddField(
            model_name='apisettings',
            name='active_model',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='+', to='chat.aimodel',
            ),
        ),
        migrations.RemoveField(
            model_name='apisettings',
            name='model_name',
        ),
    ]