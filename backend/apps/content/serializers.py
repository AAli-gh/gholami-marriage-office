from rest_framework import serializers

from .models import FAQ, RequiredDocument


class RequiredDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = RequiredDocument
        fields = ("id", "title", "description", "category", "guidance_url", "source_name", "source_url", "verified_at")


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ("id", "question", "answer", "category")
