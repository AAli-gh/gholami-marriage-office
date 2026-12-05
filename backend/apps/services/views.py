from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny

from .models import Service
from .serializers import ServiceSerializer


class ServiceListView(ListAPIView):
    permission_classes = [AllowAny]
    throttle_scope = "public_read"
    serializer_class = ServiceSerializer
    queryset = Service.objects.filter(is_published=True)
    pagination_class = None
