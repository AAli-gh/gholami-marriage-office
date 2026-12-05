from django.contrib import admin
from django.urls import include, path

from apps.appointments.views import AdminAppointmentDetailView, AdminAppointmentListView
from apps.appointments.urls import urlpatterns as appointment_urls
from apps.content.views import DocumentListView, FAQListView
from apps.consultations.views import ConsultationAdminDetailView, ConsultationAdminListView
from apps.office.views import OfficeProfileView
from apps.services.views import ServiceListView
from apps.staff.views import CSRFTokenView, StaffLogoutView, StaffSessionView

api_v1 = [
    path("csrf/", CSRFTokenView.as_view(), name="csrf-token"),
    path("staff/session/", StaffSessionView.as_view(), name="staff-session"),
    path("staff/logout/", StaffLogoutView.as_view(), name="staff-logout"),
    path("appointments/", include(appointment_urls)),
    path("consultations/", include("apps.consultations.urls")),
    path("admin/consultations/", ConsultationAdminListView.as_view(), name="admin-consultations"),
    path("admin/consultations/<uuid:pk>/", ConsultationAdminDetailView.as_view(), name="admin-consultation-detail"),
    path("admin/appointments/", AdminAppointmentListView.as_view(), name="admin-appointments"),
    path("admin/appointments/<uuid:pk>/", AdminAppointmentDetailView.as_view(), name="admin-appointment-detail"),
    path("services/", ServiceListView.as_view(), name="services"),
    path("documents/", DocumentListView.as_view(), name="documents"),
    path("faqs/", FAQListView.as_view(), name="faqs"),
    path("office/", OfficeProfileView.as_view(), name="office"),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include((api_v1, "api"))),
]
