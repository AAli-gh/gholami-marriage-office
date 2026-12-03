from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.audit.admin import AuditAdminMixin
from .models import StaffUser


@admin.register(StaffUser)
class StaffUserAdmin(AuditAdminMixin, UserAdmin):
    list_display = ("username", "display_name", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    fieldsets = UserAdmin.fieldsets + (("سطح دسترسی", {"fields": ("role", "display_name")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("سطح دسترسی", {"fields": ("role", "display_name")}),)
