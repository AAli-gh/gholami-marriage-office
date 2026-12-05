from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError

from apps.audit.admin import AuditAdminMixin
from .models import ConsultationRequest


class ConsultationRequestAdminForm(forms.ModelForm):
    class Meta:
        model = ConsultationRequest
        fields = "__all__"

    def clean_status(self):
        target = self.cleaned_data["status"]
        if self.instance.pk and not self.instance.can_transition_to(target):
            raise ValidationError("تغییر وضعیت درخواست مجاز نیست.")
        return target


@admin.register(ConsultationRequest)
class ConsultationRequestAdmin(AuditAdminMixin, admin.ModelAdmin):
    form = ConsultationRequestAdminForm
    list_display = ("created_at", "full_name", "phone_number", "topic", "status")
    list_filter = ("status", "topic", "created_at")
    search_fields = ("full_name", "phone_number")
    readonly_fields = ("id", "full_name", "phone_number", "topic", "message", "consented_at", "created_at", "updated_at")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_view_permission(self, request, obj=None):
        return bool(
            request.user.is_active and request.user.is_staff
            and (request.user.is_manager or super().has_view_permission(request, obj))
        )

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff and request.user.is_manager)

    def has_delete_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff and request.user.is_manager)
