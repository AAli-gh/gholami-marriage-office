from django.contrib import admin

from apps.audit.admin import AuditAdminMixin
from .models import FAQ, RequiredDocument


@admin.register(RequiredDocument)
class RequiredDocumentAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("title", "category", "is_verified", "verified_at", "is_published", "sort_order")
    list_filter = ("is_published", "is_verified", "category")
    search_fields = ("title", "description", "source_name")


@admin.register(FAQ)
class FAQAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("question", "category", "is_published", "sort_order")
    list_filter = ("is_published", "category")
    search_fields = ("question", "answer")
