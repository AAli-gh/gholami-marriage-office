from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.appointments.filters import AppointmentFilter
from apps.appointments.models import Appointment, SlotGuard
from apps.appointments.scheduling import available_times, slot_is_available, slot_payload
from apps.appointments.serializers import (
    AppointmentAdminSerializer,
    AppointmentCreateSerializer,
    AppointmentCreatedSerializer,
    AppointmentTrackingSerializer,
    AvailableSlotsQuerySerializer,
    TrackingRequestSerializer,
)
from apps.audit.services import record_staff_event
from apps.notifications.services import notify_appointment_received, notify_appointment_status
from apps.permissions import CanViewAppointmentData, IsOfficeManager


class CsrfProtectedAPIView(APIView):
    """DRF marks APIViews exempt at the outer middleware; enforce CSRF within dispatch."""

    @method_decorator(csrf_protect)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


class AppointmentCreateView(CsrfProtectedAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "appointment_create"

    def post(self, request):
        serializer = AppointmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        day = serializer.validated_data["requested_date"]
        requested_time = serializer.validated_data["requested_time"]
        try:
            with transaction.atomic():
                guard, _ = SlotGuard.objects.get_or_create(slot_date=day, slot_time=requested_time)
                SlotGuard.objects.select_for_update().get(pk=guard.pk)
                if not slot_is_available(day, requested_time):
                    return Response({"detail": "این زمان در حال حاضر قابل درخواست نیست. زمان دیگری انتخاب کنید."}, status=status.HTTP_409_CONFLICT)
                appointment = serializer.save()
                transaction.on_commit(lambda: notify_appointment_received(appointment), robust=True)
        except IntegrityError:
            return Response({"detail": "امکان ثبت درخواست برای این زمان وجود ندارد. دوباره بررسی کنید."}, status=status.HTTP_409_CONFLICT)
        return Response(AppointmentCreatedSerializer(appointment).data, status=status.HTTP_201_CREATED)


class AppointmentTrackView(CsrfProtectedAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "appointment_track"

    def post(self, request):
        serializer = TrackingRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appointment = Appointment.objects.filter(
            tracking_code=serializer.validated_data["tracking_code"],
            phone_number=serializer.validated_data["phone_number"],
        ).first()
        if not appointment:
            return Response({"detail": "درخواستی با این اطلاعات پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)
        return Response(AppointmentTrackingSerializer(appointment).data)


class AppointmentCancelView(CsrfProtectedAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "appointment_cancel"

    def post(self, request):
        serializer = TrackingRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                appointment = Appointment.objects.select_for_update().filter(
                    tracking_code=serializer.validated_data["tracking_code"],
                    phone_number=serializer.validated_data["phone_number"],
                ).first()
                if not appointment:
                    return Response({"detail": "درخواستی با این اطلاعات پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)
                if appointment.status not in {Appointment.Status.PENDING, Appointment.Status.APPROVED}:
                    return Response({"detail": "این درخواست در وضعیت فعلی قابل لغو نیست."}, status=status.HTTP_409_CONFLICT)
                appointment.status = Appointment.Status.CANCELLED
                appointment.confirmed_date = None
                appointment.confirmed_time = None
                appointment.save(update_fields=("status", "confirmed_date", "confirmed_time", "updated_at"))
        except IntegrityError:
            return Response({"detail": "لغو درخواست انجام نشد. دوباره تلاش کنید."}, status=status.HTTP_409_CONFLICT)
        return Response(AppointmentTrackingSerializer(appointment).data)


class AvailableSlotsView(CsrfProtectedAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "available_slots"

    def get(self, request):
        serializer = AvailableSlotsQuerySerializer(data={"date": request.query_params.get("date", "")})
        serializer.is_valid(raise_exception=True)
        day = serializer.validated_data["date"]
        return Response(slot_payload(day, available_times(day)))


@method_decorator(never_cache, name="dispatch")
class AdminAppointmentListView(generics.ListAPIView):
    permission_classes = [CanViewAppointmentData]
    throttle_scope = "staff_read"
    serializer_class = AppointmentAdminSerializer
    queryset = Appointment.objects.all().select_related()
    filterset_class = AppointmentFilter
    ordering_fields = ("created_at", "requested_date", "status")
    ordering = ("-created_at",)


@method_decorator(never_cache, name="dispatch")
class AdminAppointmentDetailView(CsrfProtectedAPIView):
    permission_classes = [IsOfficeManager]
    throttle_scope = "staff_write"

    def patch(self, request, pk):
        try:
            with transaction.atomic():
                appointment = Appointment.objects.select_for_update().get(pk=pk)
                previous_status = appointment.status
                previous_confirmed = (appointment.confirmed_date, appointment.confirmed_time)
                serializer = AppointmentAdminSerializer(appointment, data=request.data, partial=True)
                serializer.is_valid(raise_exception=True)
                values = serializer.validated_data
                target_status = values.get("status", appointment.status)
                confirmed_date = values.get("confirmed_date", appointment.confirmed_date)
                confirmed_time = values.get("confirmed_time", appointment.confirmed_time)
                confirmed_slot_changed = (confirmed_date, confirmed_time) != previous_confirmed
                needs_slot_validation = (
                    target_status == Appointment.Status.APPROVED
                    and (appointment.status != Appointment.Status.APPROVED or confirmed_slot_changed)
                ) or (
                    target_status == Appointment.Status.COMPLETED and confirmed_slot_changed
                )
                if needs_slot_validation:
                    if not confirmed_date or not confirmed_time:
                        return Response({"detail": "برای تأیید باید تاریخ و ساعت قطعی مشخص باشد."}, status=status.HTTP_400_BAD_REQUEST)
                    guard, _ = SlotGuard.objects.get_or_create(slot_date=confirmed_date, slot_time=confirmed_time)
                    SlotGuard.objects.select_for_update().get(pk=guard.pk)
                    if not slot_is_available(confirmed_date, confirmed_time, exclude_appointment_id=appointment.pk):
                        return Response({"detail": "این زمان خارج از ساعات مجاز یا قبلاً تأیید شده است."}, status=status.HTTP_409_CONFLICT)
                updated = serializer.save()
                changes = {}
                if previous_status != updated.status:
                    changes["status"] = {"from": previous_status, "to": updated.status}
                current_confirmed = (updated.confirmed_date, updated.confirmed_time)
                if previous_confirmed != current_confirmed:
                    changes["confirmed_slot_changed"] = True
                if changes or "admin_note" in values:
                    record_staff_event(
                        actor=request.user,
                        action="appointment_updated",
                        obj=updated,
                        changes=changes or {"admin_note_updated": True},
                        request=request,
                    )
                if previous_status != updated.status:
                    transaction.on_commit(lambda: notify_appointment_status(updated, actor=request.user), robust=True)
        except Appointment.DoesNotExist:
            return Response({"detail": "درخواست پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)
        except IntegrityError:
            return Response({"detail": "این زمان هم‌زمان توسط درخواست دیگری تأیید شده است."}, status=status.HTTP_409_CONFLICT)
        return Response(AppointmentAdminSerializer(updated).data)
