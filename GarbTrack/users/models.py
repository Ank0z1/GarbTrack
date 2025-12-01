from __future__ import annotations

import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_api_key() -> str:
    """Generate an API key for an operator."""
    return secrets.token_hex(24)


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    company_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    api_key = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
        default=generate_api_key,
    )
    timezone_label = models.CharField(
        max_length=64,
        default="Europe/Samara",
        help_text="Часовой пояс пользователя для уведомлений",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self) -> str:
        return f"Профиль {self.user.username}"

    def regenerate_api_key(self) -> str:
        self.api_key = generate_api_key()
        self.updated_at = timezone.now()
        self.save(update_fields=["api_key", "updated_at"])
        return self.api_key


