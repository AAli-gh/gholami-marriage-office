from django.contrib.auth import logout
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.permissions import IsOfficeStaff
from .serializers import StaffSessionSerializer


@method_decorator(ensure_csrf_cookie, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class CSRFTokenView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "csrf_token"

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(never_cache, name="dispatch")
class StaffSessionView(APIView):
    permission_classes = [IsAuthenticated, IsOfficeStaff]
    throttle_scope = "staff_read"

    def get(self, request):
        user = request.user
        return Response(StaffSessionSerializer({
            "id": user.pk,
            "username": user.get_username(),
            "display_name": user.staff_display_name,
            "role": user.role,
        }).data)


class StaffLogoutView(APIView):
    permission_classes = [IsAuthenticated, IsOfficeStaff]
    throttle_scope = "staff_write"

    def post(self, request):
        logout(request)
        return Response({"detail": "از پنل خارج شدید."})
