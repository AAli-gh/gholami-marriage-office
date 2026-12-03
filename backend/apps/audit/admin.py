from django.contrib import admin

from .services import record_staff_event
from .models import AuditEvent


class AuditAdminMixin:
    """Record admin changes while keeping submitted field values out of the audit payload."""

    def save_model(self, request, obj, form, change):
        action = "admin_object_updated" if change else "admin_object_created"
        changed_fields = list(form.changed_data) if change else []
        super().save_model(request, obj, form, change)
        record_staff_event(
            actor=request.user,
            action=action,
            obj=obj,
            changes={"changed_fields": changed_fields},
            request=request,
        )

    def delete_model(self, request, obj):
        record_staff_event(actor=request.user, action="admin_object_deleted", obj=obj, changes={}, request=request)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset.iterator():
            record_staff_event(actor=request.user, action="admin_object_deleted", obj=obj, changes={}, request=request)
        super().delete_queryset(request, queryset)


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "object_type", "object_id", "source_ip")
    list_filter = ("action", "object_type", "created_at")
    search_fields = ("object_id", "actor__username")
    readonly_fields = ("actor", "action", "object_type", "object_id", "changes", "source_ip", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
