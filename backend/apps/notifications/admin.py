from django.contrib import admin

from .models import SMSMessage


@admin.register(SMSMessage)
class SMSMessageAdmin(admin.ModelAdmin):
    list_display = ("template", "phone_number", "status", "created_at", "sent_at")
    list_filter = ("status", "template", "created_at")
    search_fields = ("phone_number", "provider_reference")
    readonly_fields = ("phone_number", "template", "status", "provider_reference", "error_summary", "created_at", "sent_at", "created_by")
