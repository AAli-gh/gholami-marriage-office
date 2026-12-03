from rest_framework import serializers

from .models import OfficeProfile


class OfficeProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfficeProfile
        fields = ("display_name", "address", "phone_number", "working_hours_note", "latitude", "longitude")
