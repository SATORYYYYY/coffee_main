from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
import random
import string


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    phone = models.CharField(max_length=32, blank=True, default="", verbose_name="Телефон")
    verification_method = models.CharField(
        max_length=10,
        choices=[('telegram', 'Telegram'), ('max', 'MAX')],
        blank=True,
        default="",
        verbose_name="Способ подтверждения"
    )
    verification_code = models.CharField(max_length=6, blank=True, default="", verbose_name="Код подтверждения")
    code_expires_at = models.DateTimeField(null=True, blank=True, verbose_name="Код действует до")
    is_phone_verified = models.BooleanField(default=False, verbose_name="Телефон подтверждён")
    telegram_chat_id = models.BigIntegerField(null=True, blank=True, verbose_name="Telegram Chat ID")

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self) -> str:
        return f"Профиль {self.user_id} - {self.phone}"

    def generate_code(self):
        """Генерирует 6-значный код подтверждения"""
        self.verification_code = ''.join(random.choices(string.digits, k=6))
        from django.utils import timezone
        from datetime import timedelta
        self.code_expires_at = timezone.now() + timedelta(minutes=10)
        self.save()
        return self.verification_code

    def is_code_valid(self, code):
        """Проверяет код и срок его действия"""
        from django.utils import timezone
        if not self.code_expires_at or timezone.now() > self.code_expires_at:
            return False
        return self.verification_code == code

    def clear_code(self):
        """Очищает код после использования"""
        self.verification_code = ""
        self.code_expires_at = None
        self.save()


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def _ensure_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


class TelegramBotUser(models.Model):
    """Любой пользователь, который взаимодействовал с ботом (нажал /start, написал
    сообщение и т.п.). Хранится независимо от регистрации на сайте, чтобы рассылка
    доходила до всех, кто хотя бы открыл бота."""

    chat_id = models.BigIntegerField(unique=True, db_index=True, verbose_name="Chat ID")
    username = models.CharField(max_length=255, blank=True, default="", verbose_name="Username")
    first_name = models.CharField(max_length=255, blank=True, default="", verbose_name="Имя")
    last_name = models.CharField(max_length=255, blank=True, default="", verbose_name="Фамилия")
    is_active = models.BooleanField(default=True, verbose_name="Активен", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Первое взаимодействие")
    last_interaction_at = models.DateTimeField(auto_now=True, verbose_name="Последнее взаимодействие")

    class Meta:
        verbose_name = "Пользователь бота"
        verbose_name_plural = "Пользователи бота"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.first_name or self.username or self.chat_id} ({self.chat_id})"


class PendingTelegramRegistration(models.Model):
    """Незавершённая регистрация/привязка через Telegram.

    Пользователь вводит телефон на сайте → создаётся запись с токеном →
    он открывает бота по диплинку (?start=<token>) и делится контактом →
    бот (через webhook) подтверждает совпадение телефона и помечает completed.
    """

    STATUS_PENDING = "pending"
    STATUS_COMPLETED = "completed"
    STATUS_EXPIRED = "expired"

    token = models.CharField(max_length=64, unique=True, db_index=True)
    phone = models.CharField(max_length=32)
    chat_id = models.BigIntegerField(null=True, blank=True)
    first_name = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=16, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        verbose_name = "Регистрация через Telegram"
        verbose_name_plural = "Регистрации через Telegram"
        ordering = ["-created_at"]

    def is_expired(self) -> bool:
        from django.utils import timezone
        return timezone.now() > self.expires_at


class Broadcast(models.Model):
    """Модель для хранения рассылок в Telegram"""

    STYLE_CHOICES = [
        ('', 'Обычный'),
        ('bold', 'Жирный'),
        ('italic', 'Курсив'),
        ('underline', 'Подчеркнутый'),
        ('strikethrough', 'Зачеркнутый'),
        ('code', 'Код'),
        ('spoiler', 'Спойлер'),
    ]

    title = models.CharField(max_length=255, blank=True, verbose_name="Заголовок")
    title_style = models.CharField(
        max_length=20,
        choices=STYLE_CHOICES,
        blank=True,
        default='bold',
        verbose_name="Стиль заголовка"
    )
    text = models.TextField(blank=True, verbose_name="Текст сообщения")
    image = models.ImageField(upload_to='broadcasts/', blank=True, null=True, verbose_name="Изображение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата отправки")
    sent_count = models.PositiveIntegerField(default=0, verbose_name="Количество отправленных")
    is_sent = models.BooleanField(default=False, verbose_name="Отправлено")

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Рассылка #{self.id} - {self.title or 'Без заголовка'}"
