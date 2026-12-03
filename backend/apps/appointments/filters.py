import django_filters
from django.core.exceptions import ValidationError as DjangoValidationError

from apps.appointments.jalali import parse_api_date
from apps.appointments.models import Appointment


class AppointmentFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Appointment.Status.choices)
    requested_date = django_filters.CharFilter(method="filter_requested_date")
    created_after = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_before = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = Appointment
        fields = ("status",)

    def filter_requested_date(self, queryset, name, value):
        try:
            date_value = parse_api_date(value)
        except DjangoValidationError:
            return queryset.none()
        return queryset.filter(requested_date=date_value)
