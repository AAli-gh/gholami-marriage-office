from datetime import date, time, timedelta

import pytest
from django.core.cache import cache
from django.contrib.auth.models import Permission
from django.urls import reverse
from rest_framework.test import APIClient

from apps.appointments.jalali import to_jalali_string
from apps.appointments.models import Appointment
from apps.audit.models import AuditEvent
from apps.office.models import WorkingHours
from apps.staff.models import StaffUser


@pytest.fixture(autouse=True)
def isolate_throttles():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def future_slot(db):
    day = date.today() + timedelta(days=7)
    WorkingHours.objects.update_or_create(
        weekday=day.weekday(),
        defaults={"opens_at": time(8), "closes_at": time(17), "slot_minutes": 60, "is_open": True},
    )
    return day, time(9)


def appointment_payload(day, slot_time=time(9), **overrides):
    payload = {
        "full_name": "سارا احمدی",
        "phone_number": "۰۹۱۲۳۴۵۶۷۸۹",
        "requested_date": to_jalali_string(day),
        "requested_time": slot_time.strftime("%H:%M"),
        "description": "",
    }
    payload.update(overrides)
    return payload


@pytest.mark.django_db
def test_create_valid_appointment_without_account(client, future_slot):
    day, slot_time = future_slot
    response = client.post(reverse("api:appointment-create"), appointment_payload(day, slot_time), format="json")

    assert response.status_code == 201
    assert response.data["status"] == Appointment.Status.PENDING
    assert response.data["tracking_code"].startswith("GH-")
    assert Appointment.objects.get().requested_date == day


@pytest.mark.django_db
def test_reject_invalid_mobile(client, future_slot):
    day, _ = future_slot
    response = client.post(reverse("api:appointment-create"), appointment_payload(day, phone_number="123"), format="json")

    assert response.status_code == 400
    assert not Appointment.objects.exists()


@pytest.mark.django_db
def test_tracking_requires_matching_code_and_mobile(client, future_slot):
    day, slot_time = future_slot
    created = client.post(reverse("api:appointment-create"), appointment_payload(day, slot_time), format="json")
    response = client.post(reverse("api:appointment-track"), {
        "tracking_code": created.data["tracking_code"], "phone_number": "09120000000",
    }, format="json")

    assert response.status_code == 404
    assert "full_name" not in response.data


@pytest.mark.django_db
def test_tracking_code_is_unique(db):
    first = Appointment.objects.create(full_name="شخص اول", phone_number="09123456789", requested_date=date.today(), requested_time=time(9))
    second = Appointment.objects.create(full_name="شخص دوم", phone_number="09123456780", requested_date=date.today(), requested_time=time(10))

    assert first.tracking_code != second.tracking_code
    assert Appointment.objects.values("tracking_code").distinct().count() == 2


def create_manager():
    return StaffUser.objects.create_user(
        username="manager", password="safe-test-password", role=StaffUser.Role.MANAGER, is_staff=True,
    )


@pytest.mark.django_db
def test_manager_can_approve_and_confirmation_is_set(client, future_slot):
    day, slot_time = future_slot
    created = client.post(reverse("api:appointment-create"), appointment_payload(day, slot_time), format="json")
    appointment = Appointment.objects.get(tracking_code=created.data["tracking_code"])
    client.force_authenticate(create_manager())

    response = client.patch(reverse("api:admin-appointment-detail", kwargs={"pk": appointment.pk}), {"status": "approved"}, format="json")

    assert response.status_code == 200
    assert response.data["status"] == "approved"
    assert response.data["confirmed_date"] == to_jalali_string(day)
    assert response.data["confirmed_time"] == "09:00"
    event = AuditEvent.objects.get(object_id=str(appointment.pk))
    assert event.changes["status"] == {"from": "pending", "to": "approved"}


@pytest.mark.django_db
def test_prevents_two_appointments_confirming_same_slot(client, future_slot):
    day, slot_time = future_slot
    first_response = client.post(reverse("api:appointment-create"), appointment_payload(day, slot_time), format="json")
    second_response = client.post(reverse("api:appointment-create"), appointment_payload(day, slot_time, phone_number="09123456780"), format="json")
    first = Appointment.objects.get(tracking_code=first_response.data["tracking_code"])
    second = Appointment.objects.get(tracking_code=second_response.data["tracking_code"])
    client.force_authenticate(create_manager())

    one = client.patch(reverse("api:admin-appointment-detail", kwargs={"pk": first.pk}), {"status": "approved"}, format="json")
    two = client.patch(reverse("api:admin-appointment-detail", kwargs={"pk": second.pk}), {"status": "approved"}, format="json")

    assert one.status_code == 200
    assert two.status_code == 409
    assert Appointment.objects.filter(status=Appointment.Status.APPROVED).count() == 1


@pytest.mark.django_db
def test_admin_appointments_reject_anonymous_user(client):
    response = client.get(reverse("api:admin-appointments"))

    assert response.status_code in {401, 403}


@pytest.mark.django_db
def test_staff_can_read_admin_list_but_cannot_change_appointment(client, future_slot):
    day, slot_time = future_slot
    created = client.post(reverse("api:appointment-create"), appointment_payload(day, slot_time), format="json")
    appointment = Appointment.objects.get(tracking_code=created.data["tracking_code"])
    staff = StaffUser.objects.create_user(username="clerk", password="safe-test-password", role=StaffUser.Role.STAFF, is_staff=True)
    client.force_authenticate(staff)

    assert client.get(reverse("api:admin-appointments")).status_code == 403
    view_permission = Permission.objects.get(content_type__app_label="appointments", codename="view_appointment")
    staff.user_permissions.add(view_permission)
    client.force_authenticate(StaffUser.objects.get(pk=staff.pk))
    assert client.get(reverse("api:admin-appointments")).status_code == 200
    changed = client.patch(reverse("api:admin-appointment-detail", kwargs={"pk": appointment.pk}), {"status": "approved"}, format="json")

    assert changed.status_code == 403
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.PENDING


@pytest.mark.django_db
def test_unsafe_public_api_requires_csrf_token(future_slot):
    day, slot_time = future_slot
    csrf_client = APIClient(enforce_csrf_checks=True)
    payload = appointment_payload(day, slot_time)
    rejected = csrf_client.post(reverse("api:appointment-create"), payload, format="json")
    assert rejected.status_code == 403

    csrf_response = csrf_client.get(reverse("api:csrf-token"))
    accepted = csrf_client.post(
        reverse("api:appointment-create"), payload, format="json",
        HTTP_X_CSRFTOKEN=csrf_response.data["csrfToken"],
    )
    assert accepted.status_code == 201


@pytest.mark.django_db
def test_appointment_tracking_is_rate_limited(client):
    payload = {"tracking_code": "GH-AAAAAAAAAAAAAAAAAAAA", "phone_number": "09123456789"}
    responses = [client.post(reverse("api:appointment-track"), payload, format="json") for _ in range(9)]

    assert all(response.status_code == 404 for response in responses[:8])
    assert responses[8].status_code == 429


@pytest.mark.django_db
def test_available_slots_returns_configured_slot(client, future_slot):
    day, slot_time = future_slot
    response = client.get(reverse("api:available-slots"), {"date": to_jalali_string(day)})

    assert response.status_code == 200
    assert f"{slot_time:%H:%M}" in {slot["time"] for slot in response.data["slots"]}
