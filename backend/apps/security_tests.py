import pytest
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.urls import reverse
from django.test import Client, override_settings
from django.utils import timezone
from datetime import date, time, timedelta
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from apps.appointments.models import Appointment
from apps.staff.models import StaffUser
from apps.services.models import Service
from apps.office.models import WorkingHours
from apps.consultations.models import ConsultationRequest


@pytest.fixture(autouse=True)
def clear_security_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_tracking_response_never_contains_contact_or_case_notes():
    appointment = Appointment.objects.create(
        full_name="نمونه محرمانه",
        phone_number="09123456789",
        requested_date="2026-12-12",
        requested_time="09:00",
        description="شرح خصوصی پرونده",
        admin_note="یادداشت داخلی",
    )

    response = APIClient().post(
        reverse("api:appointment-track"),
        {"tracking_code": appointment.tracking_code, "phone_number": appointment.phone_number},
        format="json",
    )

    assert response.status_code == 200
    assert set(response.data) == {
        "tracking_code", "status", "status_label", "requested_date", "requested_time",
        "confirmed_date", "confirmed_time",
    }
    assert "نمونه محرمانه" not in str(response.data)
    assert "شرح خصوصی پرونده" not in str(response.data)
    assert "یادداشت داخلی" not in str(response.data)


@pytest.mark.django_db
def test_inactive_staff_cannot_read_staff_api():
    user = StaffUser.objects.create_user(username="inactive", password="safe-test-password", is_staff=True, is_active=False)
    client = APIClient()
    client.force_authenticate(user)

    response = client.get(reverse("api:admin-appointments"))

    assert response.status_code == 403


@pytest.mark.django_db
def test_unpublished_services_are_not_public():
    Service.objects.create(title="منتشرشده", slug="published", summary="نمایش عمومی", is_published=True)
    Service.objects.create(title="پیش‌نویس", slug="draft", summary="محرمانه", is_published=False)

    response = APIClient().get(reverse("api:services"))

    assert response.status_code == 200
    assert [item["slug"] for item in response.data] == ["published"]


@pytest.mark.django_db
@override_settings(CORS_ALLOWED_ORIGINS=["https://site.example"], CORS_ALLOW_CREDENTIALS=True)
def test_cors_does_not_reflect_untrusted_origin():
    response = APIClient().get(reverse("api:services"), HTTP_ORIGIN="https://attacker.example")

    assert response.status_code == 200
    assert "Access-Control-Allow-Origin" not in response.headers
    assert "Access-Control-Allow-Credentials" not in response.headers


@override_settings(ALLOWED_HOSTS=["trusted.example"])
def test_unlisted_host_is_rejected():
    response = Client().get(reverse("api:services"), HTTP_HOST="attacker.example")

    assert response.status_code == 400


@pytest.mark.django_db
def test_public_content_reads_are_rate_limited(monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"public_read": "2/minute"})
    client = APIClient()

    assert client.get(reverse("api:services")).status_code == 200
    assert client.get(reverse("api:services")).status_code == 200
    assert client.get(reverse("api:services")).status_code == 429


@pytest.mark.django_db
def test_api_rejects_form_encoded_mutations():
    response = APIClient().post(
        reverse("api:appointment-create"),
        {"full_name": "Test Person", "phone_number": "09123456789"},
        format="multipart",
    )

    assert response.status_code == 415


@pytest.mark.django_db
def test_manager_session_mutation_requires_csrf():
    day = date.today() + timedelta(days=7)
    WorkingHours.objects.update_or_create(
        weekday=day.weekday(),
        defaults={"opens_at": time(8), "closes_at": time(17), "slot_minutes": 60, "is_open": True},
    )
    appointment = Appointment.objects.create(
        full_name="نمونه آزمایشی", phone_number="09123456789", requested_date=day, requested_time=time(9),
    )
    StaffUser.objects.create_user(
        username="csrf-manager", password="safe-test-password", role=StaffUser.Role.MANAGER, is_staff=True,
    )
    client = APIClient(enforce_csrf_checks=True)
    assert client.login(username="csrf-manager", password="safe-test-password")

    url = reverse("api:admin-appointment-detail", kwargs={"pk": appointment.pk})
    denied = client.patch(url, {"status": "approved"}, format="json")
    assert denied.status_code == 403

    csrf_response = client.get(reverse("api:csrf-token"))
    accepted = client.patch(
        url, {"status": "approved"}, format="json",
        HTTP_X_CSRFTOKEN=csrf_response.data["csrfToken"],
    )
    assert accepted.status_code == 200


def test_api_defaults_fail_closed_and_accept_json_only():
    from django.conf import settings

    assert settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] == [
        "rest_framework.permissions.IsAuthenticated",
    ]
    assert settings.REST_FRAMEWORK["DEFAULT_PARSER_CLASSES"] == [
        "rest_framework.parsers.JSONParser",
    ]
    assert set(settings.REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"]) == {
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    }


@pytest.mark.django_db
def test_csrf_tokens_are_not_cacheable():
    response = APIClient().get(reverse("api:csrf-token"))

    assert response.status_code == 200
    assert "no-store" in response.headers.get("Cache-Control", "")


def consultation_payload(**overrides):
    return {
        "full_name": "کاربر آزمایشی",
        "phone_number": "۰۹۱۲۳۴۵۶۷۸۹",
        "topic": "family",
        "message": "جزئیات فرضی پرونده",
        "consent": True,
        **overrides,
    }


@pytest.mark.django_db
def test_public_consultation_create_returns_no_personal_or_case_data():
    response = APIClient().post(reverse("api:consultation-create"), consultation_payload(), format="json")

    assert response.status_code == 201
    assert set(response.data) == {"id", "status", "created_at"}
    assert response.data["status"] == ConsultationRequest.Status.PENDING
    assert ConsultationRequest.objects.get().phone_number == "09123456789"
    assert "کاربر آزمایشی" not in str(response.data)
    assert "فرضی پرونده" not in str(response.data)


@pytest.mark.django_db
def test_consultation_rejects_bad_phone_and_oversized_message():
    client = APIClient()
    bad_phone = client.post(reverse("api:consultation-create"), consultation_payload(phone_number="123"), format="json")
    oversized = client.post(
        reverse("api:consultation-create"), consultation_payload(message="x" * 1001), format="json",
    )

    assert bad_phone.status_code == 400
    assert oversized.status_code == 400
    assert not ConsultationRequest.objects.exists()


@pytest.mark.django_db
def test_consultation_requires_explicit_consent():
    response = APIClient().post(
        reverse("api:consultation-create"), consultation_payload(consent=False), format="json",
    )

    assert response.status_code == 400
    assert not ConsultationRequest.objects.exists()


@pytest.mark.django_db
def test_consultation_create_requires_csrf():
    client = APIClient(enforce_csrf_checks=True)
    url = reverse("api:consultation-create")
    assert client.post(url, consultation_payload(), format="json").status_code == 403
    token = client.get(reverse("api:csrf-token")).data["csrfToken"]
    accepted = client.post(url, consultation_payload(), format="json", HTTP_X_CSRFTOKEN=token)
    assert accepted.status_code == 201


@pytest.mark.django_db
def test_consultation_list_is_staff_only_and_manager_can_advance_status():
    item = ConsultationRequest.objects.create(
        full_name="کاربر آزمایشی", phone_number="09123456789", topic=ConsultationRequest.Topic.FAMILY,
        message="جزئیات فرضی پرونده", consented_at=timezone.now(),
    )
    client = APIClient()
    list_url = reverse("api:admin-consultations")
    detail_url = reverse("api:admin-consultation-detail", kwargs={"pk": item.pk})
    assert client.get(list_url).status_code in {401, 403}

    staff = StaffUser.objects.create_user(username="consult-staff", password="safe-test-password", is_staff=True)
    client.force_authenticate(staff)
    assert client.get(list_url).status_code == 403
    view_permission = Permission.objects.get(
        content_type__app_label="consultations", codename="view_consultationrequest",
    )
    staff.user_permissions.add(view_permission)
    client.force_authenticate(StaffUser.objects.get(pk=staff.pk))
    staff_list = client.get(list_url)
    assert staff_list.status_code == 200
    assert "no-store" in staff_list.headers.get("Cache-Control", "")
    assert client.patch(detail_url, {"status": "contacted"}, format="json").status_code == 403

    manager = StaffUser.objects.create_user(
        username="consult-manager", password="safe-test-password", role=StaffUser.Role.MANAGER, is_staff=True,
    )
    client.force_authenticate(manager)
    changed = client.patch(detail_url, {"status": "contacted"}, format="json")
    assert changed.status_code == 200
    assert changed.data["status"] == ConsultationRequest.Status.CONTACTED
    assert "phone_number" in changed.data  # Visible only to authenticated staff.

    closed = client.patch(detail_url, {"status": "closed"}, format="json")
    assert closed.status_code == 200
    forbidden_transition = client.patch(detail_url, {"status": "pending"}, format="json")
    assert forbidden_transition.status_code == 400


@pytest.mark.django_db
def test_consultation_status_change_is_audited_without_message():
    from apps.audit.models import AuditEvent

    item = ConsultationRequest.objects.create(
        full_name="کاربر آزمایشی", phone_number="09123456789", topic=ConsultationRequest.Topic.FAMILY,
        message="متن خصوصی که نباید وارد audit شود", consented_at=timezone.now(),
    )
    manager = StaffUser.objects.create_user(
        username="audited-manager", password="safe-test-password", role=StaffUser.Role.MANAGER, is_staff=True,
    )
    client = APIClient()
    client.force_authenticate(manager)
    response = client.patch(
        reverse("api:admin-consultation-detail", kwargs={"pk": item.pk}), {"status": "contacted"}, format="json",
    )

    assert response.status_code == 200
    event = AuditEvent.objects.get(object_id=str(item.pk), action="consultation_status_changed")
    assert event.changes == {"status": {"from": "pending", "to": "contacted"}}
    assert "متن خصوصی" not in str(event.changes)


@pytest.mark.django_db
def test_consultation_admin_patch_requires_csrf():
    item = ConsultationRequest.objects.create(
        full_name="کاربر آزمایشی", phone_number="09123456789", topic=ConsultationRequest.Topic.FAMILY,
        consented_at=timezone.now(),
    )
    StaffUser.objects.create_user(
        username="csrf-consult-manager", password="safe-test-password", role=StaffUser.Role.MANAGER, is_staff=True,
    )
    client = APIClient(enforce_csrf_checks=True)
    assert client.login(username="csrf-consult-manager", password="safe-test-password")
    url = reverse("api:admin-consultation-detail", kwargs={"pk": item.pk})
    assert client.patch(url, {"status": "contacted"}, format="json").status_code == 403
    token = client.get(reverse("api:csrf-token")).data["csrfToken"]
    accepted = client.patch(url, {"status": "contacted"}, format="json", HTTP_X_CSRFTOKEN=token)
    assert accepted.status_code == 200


@pytest.mark.django_db
def test_consultation_creation_is_rate_limited(monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"consultation_create": "2/minute"})
    client = APIClient()
    url = reverse("api:consultation-create")

    assert client.post(url, consultation_payload(), format="json").status_code == 201
    assert client.post(url, consultation_payload(phone_number="09123456780"), format="json").status_code == 201
    assert client.post(url, consultation_payload(phone_number="09123456781"), format="json").status_code == 429
