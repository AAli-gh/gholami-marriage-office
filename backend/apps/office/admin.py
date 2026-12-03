from django.contrib import admin

from apps.audit.admin import AuditAdminMixin
from .models import OfficeClosure, OfficeProfile, WorkingHours


@admin.register(OfficeProfile)
class OfficeProfileAdmin(AuditAdminMixin, admin.ModelAdmin):
    def has_add_permission(self, request):
        return not OfficeProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WorkingHours)
class WorkingHoursAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("weekday", "opens_at", "closes_at", "slot_minutes", "is_open")
    list_editable = ("opens_at", "closes_at", "slot_minutes", "is_open")


@admin.register(OfficeClosure)
class OfficeClosureAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("date", "reason")
    date_hierarchy = "date"
