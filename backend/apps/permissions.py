from rest_framework.permissions import BasePermission


class IsOfficeStaff(BasePermission):
    message = "ورود کارکنان دفترخانه الزامی است."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_staff)


class IsOfficeManager(IsOfficeStaff):
    message = "این عملیات فقط برای مدیر دفترخانه مجاز است."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and bool(request.user.is_manager)


class CanViewAppointmentData(IsOfficeStaff):
    message = "برای مشاهدهٔ اطلاعات نوبت، مجوز مشاهده لازم است."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and (
            request.user.is_manager or request.user.has_perm("appointments.view_appointment")
        )


class CanViewConsultationData(IsOfficeStaff):
    message = "برای مشاهدهٔ درخواست‌های مشاوره، مجوز مشاهده لازم است."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and (
            request.user.is_manager or request.user.has_perm("consultations.view_consultationrequest")
        )
