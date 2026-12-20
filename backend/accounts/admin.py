from django.contrib import admin

from .models import Trainer


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("user__username", "user__email", "phone")
