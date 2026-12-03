from rest_framework.response import Response
from rest_framework.views import APIView

from .models import OfficeProfile
from .serializers import OfficeProfileSerializer


class OfficeProfileView(APIView):
    def get(self, request):
        office = OfficeProfile.objects.filter(pk=1).first()
        if office is None:
            return Response({
                "display_name": "دفتر ازدواج غلامی",
                "address": "",
                "phone_number": "",
                "working_hours_note": "",
                "latitude": None,
                "longitude": None,
            })
        return Response(OfficeProfileSerializer(office).data)
