from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.appointments.jalali import parse_api_date, to_jalali_string
from apps.appointments.models import Appointment
from apps.appointments.validators import normalize_iranian_mobile


class JalaliDateField(serializers.DateField):
    def to_internal_value(self, value):
        try:
            return parse_api_date(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc

    def to_representation(self, value):
        return to_jalali_string(value) if value else None


class IranianMobileField(serializers.CharField):
    default_error_messages = {"invalid": "شماره موبایل معتبر وارد کنید."}

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_iranian_mobile(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc


class AppointmentCreateSerializer(serializers.ModelSerializer):
    phone_number = IranianMobileField(max_length=32)
    requested_date = JalaliDateField()
    requested_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"])

    class Meta:
        model = Appointment
        fields = ("full_name", "phone_number", "requested_date", "requested_time", "description")
        extra_kwargs = {"full_name": {"min_length": 3}, "description": {"required": False, "allow_blank": True}}

    def validate_full_name(self, value):
        value = " ".join(value.split())
        if len(value) < 3:
            raise serializers.ValidationError("نام و نام خانوادگی را کامل وارد کنید.")
        return value


class AppointmentCreatedSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Appointment
        fields = ("tracking_code", "status", "status_label", "created_at")


class TrackingRequestSerializer(serializers.Serializer):
    tracking_code = serializers.CharField(max_length=40, trim_whitespace=True)
    phone_number = IranianMobileField(max_length=32)

    def validate_tracking_code(self, value):
        value = value.strip().upper()
        if not value.startswith("GH-") or not value[3:].isalnum():
            raise serializers.ValidationError("کد پیگیری معتبر وارد کنید.")
        return value


class AppointmentTrackingSerializer(serializers.ModelSerializer):
    requested_date = JalaliDateField(read_only=True)
    confirmed_date = JalaliDateField(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    requested_time = serializers.TimeField(format="%H:%M", read_only=True)
    confirmed_time = serializers.TimeField(format="%H:%M", read_only=True)

    class Meta:
        model = Appointment
        fields = ("tracking_code", "status", "status_label", "requested_date", "requested_time", "confirmed_date", "confirmed_time")


class AppointmentCancellationSerializer(TrackingRequestSerializer):
    pass


class AppointmentAdminSerializer(serializers.ModelSerializer):
    requested_date = JalaliDateField(read_only=True)
    confirmed_date = JalaliDateField(required=False, allow_null=True)
    requested_time = serializers.TimeField(format="%H:%M", read_only=True)
    confirmed_time = serializers.TimeField(format="%H:%M", required=False, allow_null=True)

    class Meta:
        model = Appointment
        fields = (
            "id", "tracking_code", "full_name", "phone_number", "requested_date", "requested_time",
            "confirmed_date", "confirmed_time", "description", "status", "admin_note", "created_at", "updated_at",
        )
        read_only_fields = ("id", "tracking_code", "full_name", "phone_number", "requested_date", "requested_time", "description", "created_at", "updated_at")

    def validate(self, attrs):
        instance = self.instance
        target_status = attrs.get("status", instance.status)
        has_confirmed_date = "confirmed_date" in attrs
        has_confirmed_time = "confirmed_time" in attrs
        if has_confirmed_date != has_confirmed_time:
            raise serializers.ValidationError("تاریخ و ساعت قطعی باید با هم تعیین شوند.")
        allowed = {
            Appointment.Status.PENDING: {Appointment.Status.PENDING, Appointment.Status.APPROVED, Appointment.Status.REJECTED, Appointment.Status.CANCELLED},
            Appointment.Status.APPROVED: {Appointment.Status.APPROVED, Appointment.Status.CANCELLED, Appointment.Status.COMPLETED},
            Appointment.Status.REJECTED: {Appointment.Status.REJECTED},
            Appointment.Status.CANCELLED: {Appointment.Status.CANCELLED},
            Appointment.Status.COMPLETED: {Appointment.Status.COMPLETED},
        }
        if target_status not in allowed[instance.status]:
            raise serializers.ValidationError({"status": "این تغییر وضعیت مجاز نیست."})
        if target_status == Appointment.Status.APPROVED:
            attrs["confirmed_date"] = attrs.get("confirmed_date") or instance.confirmed_date or instance.requested_date
            attrs["confirmed_time"] = attrs.get("confirmed_time") or instance.confirmed_time or instance.requested_time
        elif target_status in {Appointment.Status.PENDING, Appointment.Status.REJECTED, Appointment.Status.CANCELLED}:
            attrs["confirmed_date"] = None
            attrs["confirmed_time"] = None
        elif target_status == Appointment.Status.COMPLETED and instance.status != Appointment.Status.APPROVED:
            raise serializers.ValidationError({"status": "فقط نوبت تأییدشده را می‌توان تکمیل کرد."})
        if (attrs.get("confirmed_date") is None) != (attrs.get("confirmed_time") is None):
            raise serializers.ValidationError("تاریخ و ساعت قطعی باید با هم تعیین شوند.")
        if target_status in {Appointment.Status.APPROVED, Appointment.Status.COMPLETED} and not attrs.get("confirmed_date", instance.confirmed_date):
            raise serializers.ValidationError("برای نوبت تأییدشده یا تکمیل‌شده تاریخ و ساعت قطعی لازم است.")
        return attrs


class AvailableSlotsQuerySerializer(serializers.Serializer):
    date = JalaliDateField()
