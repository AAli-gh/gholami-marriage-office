from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView

from apps.audit.services import record_staff_event
from apps.permissions import CanViewConsultationData, IsOfficeManager
from .models import ConsultationRequest
from .serializers import ConsultationAdminSerializer, ConsultationCreateSerializer, ConsultationCreatedSerializer


class CsrfProtectedAPIView(APIView):
    @method_decorator(csrf_protect)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


class ConsultationCreateView(CsrfProtectedAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]
    throttle_scope = "consultation_create"

    def post(self, request):
        serializer = ConsultationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        consultation = serializer.save()
        return Response(ConsultationCreatedSerializer(consultation).data, status=201)


@method_decorator(never_cache, name="dispatch")
class ConsultationAdminListView(generics.ListAPIView):
    permission_classes = [CanViewConsultationData]
    throttle_scope = "staff_read"
    serializer_class = ConsultationAdminSerializer
    queryset = ConsultationRequest.objects.all().select_related()
    filterset_fields = ("status", "topic")
    ordering_fields = ("created_at", "status", "topic")
    ordering = ("-created_at",)


@method_decorator(never_cache, name="dispatch")
class ConsultationAdminDetailView(CsrfProtectedAPIView):
    permission_classes = [IsOfficeManager]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_write"

    def patch(self, request, pk):
        with transaction.atomic():
            try:
                consultation = ConsultationRequest.objects.select_for_update().get(pk=pk)
            except ConsultationRequest.DoesNotExist:
                return Response({"detail": "درخواست پیدا نشد."}, status=404)
            old_status = consultation.status
            serializer = ConsultationAdminSerializer(consultation, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            consultation = serializer.save()
            if consultation.status != old_status:
                record_staff_event(
                    actor=request.user,
                    action="consultation_status_changed",
                    obj=consultation,
                    changes={"status": {"from": old_status, "to": consultation.status}},
                    request=request,
                )
        return Response(ConsultationAdminSerializer(consultation).data)
