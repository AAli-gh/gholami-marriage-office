from django.contrib import admin

from .models import Appointment, SlotGuard


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("tracking_code", "full_name", "phone_number", "requested_date", "status", "created_at")
    list_filter = ("status", "requested_date", "created_at")
    search_fields = ("tracking_code", "full_name", "phone_number")
    readonly_fields = ("id", "tracking_code", "created_at", "updated_at")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return bool(
            request.user.is_active
            and request.user.is_staff
            and (request.user.is_manager or request.user.has_perm("appointments.view_appointment"))
        )


@admin.register(SlotGuard)
class SlotGuardAdmin(admin.ModelAdmin):
    list_display = ("slot_date", "slot_time")
    date_hierarchy = "slot_date"
    def has_module_permission(self, request):
        return request.user.is_superuser
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
