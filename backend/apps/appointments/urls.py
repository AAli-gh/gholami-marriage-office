from django.urls import path

from .views import AppointmentCancelView, AppointmentCreateView, AppointmentTrackView, AvailableSlotsView

urlpatterns = [
    path("", AppointmentCreateView.as_view(), name="appointment-create"),
    path("track/", AppointmentTrackView.as_view(), name="appointment-track"),
    path("cancel/", AppointmentCancelView.as_view(), name="appointment-cancel"),
    path("available-slots/", AvailableSlotsView.as_view(), name="available-slots"),
]
