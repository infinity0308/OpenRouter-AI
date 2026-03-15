from django.db import models
import uuid


class AIModel(models.Model):
    """A saved AI model the user can pick from in Settings."""
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    display_name = models.CharField(max_length=100)          # e.g. "Claude Opus 4.6"
    model_string = models.CharField(max_length=200, unique=True)  # e.g. "anthropic/claude-opus-4.6"
    supports_reasoning = models.BooleanField(default=False)
    notes        = models.CharField(max_length=300, blank=True, default='')
    is_default   = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)
    order        = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'display_name']

    def __str__(self):
        return f'{self.display_name} ({self.model_string})'

    def save(self, *args, **kwargs):
        # Enforce single default: clear others when this one is set as default
        if self.is_default:
            AIModel.objects.exclude(pk=self.pk).filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

    @classmethod
    def get_default(cls):
        return cls.objects.filter(is_default=True).first() or cls.objects.first()


class APISettings(models.Model):
    """Singleton row (pk=1) — global app settings."""
    openrouter_api_key = models.CharField(max_length=200, blank=True, default='')
    active_model       = models.ForeignKey(
        AIModel, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+'
    )
    reasoning_enabled  = models.BooleanField(default=True)
    system_prompt      = models.TextField(blank=True, default='')
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'API Settings'

    def __str__(self):
        masked = ('*' * 8 + self.openrouter_api_key[-4:]) if len(self.openrouter_api_key) > 4 else '(not set)'
        return f'Settings — key: {masked}'

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def get_model_string(self):
        """Return the model string to send to the API."""
        if self.active_model_id:
            return self.active_model.model_string
        default = AIModel.get_default()
        return default.model_string if default else 'anthropic/claude-opus-4.6'

    def get_reasoning(self):
        """Return whether the active model supports reasoning and it's enabled."""
        if self.active_model_id and not self.active_model.supports_reasoning:
            return False
        return self.reasoning_enabled


class Conversation(models.Model):
    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title      = models.CharField(max_length=200, default='New conversation')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.title

    def auto_title(self):
        first = self.messages.filter(role='user').first()
        if first:
            self.title = first.content[:80]
            self.save(update_fields=['title'])


class Message(models.Model):
    ROLE_CHOICES = [('user', 'User'), ('assistant', 'Assistant')]

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    role         = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content      = models.TextField()
    reasoning_details_json = models.TextField(blank=True, default='')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'[{self.role}] {self.content[:60]}'

    def get_reasoning_details(self):
        import json
        if self.reasoning_details_json:
            try:
                return json.loads(self.reasoning_details_json)
            except Exception:
                pass
        return None

    def set_reasoning_details(self, details):
        import json
        self.reasoning_details_json = json.dumps(details) if details else ''