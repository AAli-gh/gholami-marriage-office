from django.contrib import admin

from apps.audit.admin import AuditAdminMixin
from .models import Service


@admin.register(Service)
class ServiceAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("title", "slug", "is_published", "sort_order", "updated_at")
    list_filter = ("is_published",)
    search_fields = ("title", "summary", "description")
    prepopulated_fields = {"slug": ("title",)}
