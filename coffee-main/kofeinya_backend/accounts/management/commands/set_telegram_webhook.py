from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts import telegram_utils


class Command(BaseCommand):
    help = (
        "Регистрирует webhook Telegram-бота. "
        "Пример: python manage.py set_telegram_webhook https://example.com"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "base_url",
            help="Базовый URL сайта (https), например https://kofeinya.example.com",
        )
        parser.add_argument(
            "--delete",
            action="store_true",
            help="Удалить webhook вместо установки.",
        )

    def handle(self, *args, **options):
        if options["delete"]:
            result = telegram_utils.delete_webhook()
            self.stdout.write(self.style.SUCCESS(f"deleteWebhook: {result}"))
            return

        if not getattr(settings, "TELEGRAM_BOT_TOKEN", ""):
            raise CommandError("TELEGRAM_BOT_TOKEN не задан в окружении.")

        secret = getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")
        if not secret:
            raise CommandError("TELEGRAM_WEBHOOK_SECRET не задан в окружении.")

        base_url = options["base_url"].rstrip("/")
        webhook_url = f"{base_url}/api/telegram/webhook/{secret}/"
        result = telegram_utils.set_webhook(webhook_url, secret_token=secret)
        self.stdout.write(self.style.SUCCESS(f"setWebhook -> {webhook_url}"))
        self.stdout.write(str(result))
