from django.utils import timezone
from django.core.exceptions import ValidationError
from rest_framework import serializers

from apps.appointments.validators import normalize_iranian_mobile
from .models import ConsultationRequest


class IranianMobileField(serializers.CharField):
    default_error_messages = {"invalid": "شماره موبایل معتبر وارد کنید."}

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_iranian_mobile(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc


class ConsultationCreateSerializer(serializers.ModelSerializer):
    phone_number = IranianMobileField(max_length=32)
    consent = serializers.BooleanField(write_only=True)

    class Meta:
        model = ConsultationRequest
        fields = ("full_name", "phone_number", "topic", "message", "consent")
        extra_kwargs = {"full_name": {"min_length": 3}, "message": {"required": False, "allow_blank": True}}

    def validate_full_name(self, value):
        value = " ".join(value.split())
        if len(value) < 3:
            raise serializers.ValidationError("نام را کامل وارد کنید.")
        return value

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError("برای ثبت درخواست، موافقت با استفاده از اطلاعات تماس لازم است.")
        return value

    def create(self, validated_data):
        validated_data.pop("consent")
        return ConsultationRequest.objects.create(consented_at=timezone.now(), **validated_data)


class ConsultationCreatedSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsultationRequest
        fields = ("id", "status", "created_at")


class ConsultationAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsultationRequest
        fields = ("id", "full_name", "phone_number", "topic", "message", "status", "consented_at", "created_at", "updated_at")
        read_only_fields = ("id", "full_name", "phone_number", "topic", "message", "consented_at", "created_at", "updated_at")

    def validate_status(self, value):
        if not self.instance.can_transition_to(value):
            raise serializers.ValidationError("تغییر وضعیت درخواست مجاز نیست.")
        return value
