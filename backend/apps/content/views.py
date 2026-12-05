from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny

from .models import FAQ, RequiredDocument
from .serializers import FAQSerializer, RequiredDocumentSerializer


class DocumentListView(ListAPIView):
    permission_classes = [AllowAny]
    throttle_scope = "public_read"
    serializer_class = RequiredDocumentSerializer
    queryset = RequiredDocument.objects.filter(
        is_published=True,
        is_verified=True,
        verified_at__isnull=False,
    ).exclude(source_name="", source_url="")
    pagination_class = None
    filterset_fields = ("category",)


class FAQListView(ListAPIView):
    permission_classes = [AllowAny]
    throttle_scope = "public_read"
    serializer_class = FAQSerializer
    queryset = FAQ.objects.filter(is_published=True)
    pagination_class = None
    filterset_fields = ("category",)
