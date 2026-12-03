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
