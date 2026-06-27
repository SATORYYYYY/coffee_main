from django.contrib import admin

from .models import Broadcast, PendingTelegramRegistration, TelegramBotUser, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "is_phone_verified", "telegram_chat_id")
    search_fields = ("user__username", "phone")
    raw_id_fields = ("user",)


@admin.register(TelegramBotUser)
class TelegramBotUserAdmin(admin.ModelAdmin):
    list_display = ("chat_id", "username", "first_name", "is_active", "created_at", "last_interaction_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("chat_id", "username", "first_name", "last_name")


@admin.register(PendingTelegramRegistration)
class PendingTelegramRegistrationAdmin(admin.ModelAdmin):
    list_display = ("phone", "status", "chat_id", "created_at", "expires_at")
    list_filter = ("status",)
    search_fields = ("phone", "token", "chat_id")


@admin.register(Broadcast)
class BroadcastAdmin(admin.ModelAdmin):
    list_display = ("title", "is_sent", "sent_count", "created_at", "sent_at")
    list_filter = ("is_sent", "created_at")
    search_fields = ("title", "text")
