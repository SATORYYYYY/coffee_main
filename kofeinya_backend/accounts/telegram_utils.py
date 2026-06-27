"""Прямая работа с Telegram Bot API из Django.

Позволяет не зависеть от внешнего бот-сервиса: рассылки и приём апдейтов
(webhook) обрабатываются прямо здесь. Все обращения к Telegram идут через
официальный API https://api.telegram.org/bot<token>/<method>.
"""

import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"


def _bot_token() -> str:
    return getattr(settings, "TELEGRAM_BOT_TOKEN", "") or ""


def _api_url(method: str) -> str:
    return f"{TELEGRAM_API_BASE}/bot{_bot_token()}/{method}"


def send_message(chat_id: int, text: str, parse_mode: str = "HTML") -> bool:
    """Отправляет текстовое сообщение пользователю бота."""
    token = _bot_token()
    if not token:
        logger.warning("TELEGRAM_BOT_TOKEN не задан — сообщение не отправлено")
        return False
    try:
        resp = requests.post(
            _api_url("sendMessage"),
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": False,
            },
            timeout=15,
        )
        return resp.status_code == 200
    except requests.RequestException as exc:
        logger.error("Ошибка sendMessage chat_id=%s: %s", chat_id, exc)
        return False


def send_photo(chat_id: int, photo_url: str, caption: str = "", parse_mode: str = "HTML") -> bool:
    """Отправляет фото с подписью пользователю бота."""
    token = _bot_token()
    if not token:
        logger.warning("TELEGRAM_BOT_TOKEN не задан — фото не отправлено")
        return False
    try:
        resp = requests.post(
            _api_url("sendPhoto"),
            json={
                "chat_id": chat_id,
                "photo": photo_url,
                "caption": caption,
                "parse_mode": parse_mode,
            },
            timeout=20,
        )
        return resp.status_code == 200
    except requests.RequestException as exc:
        logger.error("Ошибка sendPhoto chat_id=%s: %s", chat_id, exc)
        return False


def broadcast_to_chats(chat_ids, text: str, photo_url: str | None = None) -> dict:
    """Отправляет сообщение списку chat_id. Возвращает счётчики."""
    sent = 0
    failed = 0
    seen: set[int] = set()
    for chat_id in chat_ids:
        if chat_id is None or chat_id in seen:
            continue
        seen.add(chat_id)
        if photo_url:
            ok = send_photo(chat_id, photo_url, caption=text)
        else:
            ok = send_message(chat_id, text)
        if ok:
            sent += 1
        else:
            failed += 1
    return {"sent_count": sent, "failed_count": failed, "total": len(seen)}


def set_webhook(url: str, secret_token: str = "") -> dict:
    """Регистрирует webhook у Telegram."""
    token = _bot_token()
    if not token:
        return {"ok": False, "error": "TELEGRAM_BOT_TOKEN не задан"}
    payload = {"url": url, "allowed_updates": ["message", "my_chat_member", "callback_query"]}
    if secret_token:
        payload["secret_token"] = secret_token
    try:
        resp = requests.post(_api_url("setWebhook"), json=payload, timeout=15)
        return resp.json()
    except requests.RequestException as exc:
        return {"ok": False, "error": str(exc)}


def delete_webhook() -> dict:
    token = _bot_token()
    if not token:
        return {"ok": False, "error": "TELEGRAM_BOT_TOKEN не задан"}
    try:
        resp = requests.post(_api_url("deleteWebhook"), timeout=15)
        return resp.json()
    except requests.RequestException as exc:
        return {"ok": False, "error": str(exc)}
