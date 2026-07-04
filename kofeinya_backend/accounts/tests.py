"""Тесты регистрации через Telegram (initiate → webhook /start → шаринг
контакта → check → complete) и связанных сценариев.

Сетевые вызовы к Telegram Bot API мокаются, чтобы тесты не ходили в сеть.
"""

from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import PendingTelegramRegistration, TelegramBotUser, UserProfile


BOT_USERNAME = "ponyatnaya_eda_bot"
BOT_TOKEN = "123456:test-token"
WEBHOOK_SECRET = "test-webhook-secret"


@override_settings(
    TELEGRAM_BOT_USERNAME=BOT_USERNAME,
    TELEGRAM_BOT_TOKEN=BOT_TOKEN,
    TELEGRAM_WEBHOOK_SECRET=WEBHOOK_SECRET,
)
class TelegramRegistrationTests(APITestCase):
    def setUp(self):
        # Сбрасываем throttle-историю (хранится в кеше), чтобы серия запросов
        # в тестах не упиралась в лимиты AuthEndpointThrottle.
        cache.clear()
        self.phone_input = "+7 (999) 123-45-67"
        self.phone_norm = "+79991234567"
        self.initiate_url = reverse("telegram_initiate_registration")
        self.complete_url = reverse("telegram_complete_registration")

    def _webhook_url(self, secret=WEBHOOK_SECRET):
        return reverse("telegram_webhook", kwargs={"secret": secret})

    # ---------- initiate ----------

    def test_initiate_returns_link_and_creates_pending(self):
        resp = self.client.post(self.initiate_url, {"phone": self.phone_input})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        reg = PendingTelegramRegistration.objects.get(phone=self.phone_norm)
        self.assertEqual(reg.status, PendingTelegramRegistration.STATUS_PENDING)
        self.assertEqual(
            data["telegram_link"], f"https://t.me/{BOT_USERNAME}?start={reg.token}"
        )
        self.assertEqual(data["token"], reg.token)
        self.assertIn("expires_in", data)

    def test_initiate_requires_phone(self):
        resp = self.client.post(self.initiate_url, {"phone": ""})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_initiate_rejects_existing_user(self):
        User.objects.create_user(username=self.phone_norm, password="whatever123")
        resp = self.client.post(self.initiate_url, {"phone": self.phone_input})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(TELEGRAM_BOT_USERNAME="")
    def test_initiate_returns_503_when_bot_not_configured(self):
        resp = self.client.post(self.initiate_url, {"phone": self.phone_input})
        self.assertEqual(resp.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(resp.json().get("code"), "telegram_not_configured")
        # «Висящих» записей быть не должно.
        self.assertFalse(PendingTelegramRegistration.objects.exists())

    # ---------- webhook ----------

    def _make_pending(self):
        return PendingTelegramRegistration.objects.create(
            token="tok-123",
            phone=self.phone_norm,
            status=PendingTelegramRegistration.STATUS_PENDING,
            expires_at=timezone.now() + timezone.timedelta(minutes=10),
        )

    def test_webhook_rejects_wrong_secret(self):
        resp = self.client.post(
            self._webhook_url("wrong-secret"),
            {"message": {"chat": {"id": 1}, "text": "/start"}},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    @mock.patch("accounts.views.requests.post")
    def test_webhook_start_binds_chat_and_requests_contact(self, mock_post):
        reg = self._make_pending()
        resp = self.client.post(
            self._webhook_url(),
            {
                "message": {
                    "chat": {"id": 555, "first_name": "Иван"},
                    "from": {"id": 555, "first_name": "Иван"},
                    "text": f"/start {reg.token}",
                }
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        reg.refresh_from_db()
        self.assertEqual(reg.chat_id, 555)
        # Пользователь бота зафиксирован для рассылок.
        self.assertTrue(TelegramBotUser.objects.filter(chat_id=555).exists())
        # Бот запросил контакт.
        self.assertTrue(mock_post.called)

    @mock.patch("accounts.telegram_utils.requests.post")
    def test_webhook_contact_matches_completes_registration(self, mock_post):
        mock_post.return_value = mock.Mock(status_code=200)
        reg = self._make_pending()
        reg.chat_id = 777
        reg.save(update_fields=["chat_id"])
        resp = self.client.post(
            self._webhook_url(),
            {
                "message": {
                    "chat": {"id": 777},
                    "from": {"id": 777, "first_name": "Пётр"},
                    "contact": {
                        "phone_number": self.phone_norm,
                        "first_name": "Пётр",
                    },
                }
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        reg.refresh_from_db()
        self.assertEqual(reg.status, PendingTelegramRegistration.STATUS_COMPLETED)

    @mock.patch("accounts.telegram_utils.requests.post")
    def test_webhook_contact_mismatch_stays_pending(self, mock_post):
        mock_post.return_value = mock.Mock(status_code=200)
        reg = self._make_pending()
        reg.chat_id = 888
        reg.save(update_fields=["chat_id"])
        resp = self.client.post(
            self._webhook_url(),
            {
                "message": {
                    "chat": {"id": 888},
                    "from": {"id": 888},
                    "contact": {"phone_number": "+79990000000"},
                }
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        reg.refresh_from_db()
        self.assertEqual(reg.status, PendingTelegramRegistration.STATUS_PENDING)

    # ---------- check ----------

    def test_check_registration_reports_status(self):
        reg = self._make_pending()
        url = reverse(
            "telegram_check_registration", kwargs={"token": reg.token}
        )
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.json()["status"], PendingTelegramRegistration.STATUS_PENDING)

    def test_check_registration_unknown_token_404(self):
        url = reverse("telegram_check_registration", kwargs={"token": "nope"})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    # ---------- complete ----------

    def test_complete_registration_creates_user(self):
        reg = self._make_pending()
        reg.status = PendingTelegramRegistration.STATUS_COMPLETED
        reg.chat_id = 999
        reg.first_name = "Мария"
        reg.save()
        resp = self.client.post(
            self.complete_url,
            {
                "token": reg.token,
                "password": "strongpass123",
                "password_confirm": "strongpass123",
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("token", resp.json())
        user = User.objects.get(username=self.phone_norm)
        self.assertEqual(user.first_name, "Мария")
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.telegram_chat_id, 999)
        self.assertTrue(profile.is_phone_verified)
        # Токен регистрации удалён после завершения.
        self.assertFalse(
            PendingTelegramRegistration.objects.filter(token=reg.token).exists()
        )

    def test_complete_registration_rejects_not_completed(self):
        reg = self._make_pending()  # статус pending
        resp = self.client.post(
            self.complete_url,
            {
                "token": reg.token,
                "password": "strongpass123",
                "password_confirm": "strongpass123",
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username=self.phone_norm).exists())

    def test_complete_registration_rejects_short_password(self):
        reg = self._make_pending()
        reg.status = PendingTelegramRegistration.STATUS_COMPLETED
        reg.save(update_fields=["status"])
        resp = self.client.post(
            self.complete_url,
            {"token": reg.token, "password": "123", "password_confirm": "123"},
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    # ---------- end-to-end ----------

    @mock.patch("accounts.views.requests.post")
    @mock.patch("accounts.telegram_utils.requests.post")
    def test_full_flow(self, mock_tg_post, mock_view_post):
        mock_tg_post.return_value = mock.Mock(status_code=200)
        mock_view_post.return_value = mock.Mock(status_code=200)

        # 1) initiate
        resp = self.client.post(self.initiate_url, {"phone": self.phone_input})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        token = resp.json()["token"]

        # 2) webhook /start <token>
        resp = self.client.post(
            self._webhook_url(),
            {
                "message": {
                    "chat": {"id": 4242, "first_name": "Аня"},
                    "from": {"id": 4242, "first_name": "Аня"},
                    "text": f"/start {token}",
                }
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # 3) шаринг контакта
        resp = self.client.post(
            self._webhook_url(),
            {
                "message": {
                    "chat": {"id": 4242},
                    "from": {"id": 4242, "first_name": "Аня"},
                    "contact": {"phone_number": self.phone_norm, "first_name": "Аня"},
                }
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # 4) check → completed
        check_url = reverse(
            "telegram_check_registration", kwargs={"token": token}
        )
        resp = self.client.get(check_url)
        self.assertEqual(resp.json()["status"], PendingTelegramRegistration.STATUS_COMPLETED)

        # 5) complete
        resp = self.client.post(
            self.complete_url,
            {
                "token": token,
                "password": "strongpass123",
                "password_confirm": "strongpass123",
            },
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        user = User.objects.get(username=self.phone_norm)
        self.assertEqual(user.first_name, "Аня")
        self.assertEqual(user.profile.telegram_chat_id, 4242)
