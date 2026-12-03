import pytest
from django.test import Client, override_settings
from django.urls import reverse


@pytest.mark.django_db
@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=2, AXES_COOLOFF_TIME=1)
def test_repeated_staff_login_failures_are_locked_out():
    client = Client()
    statuses = []
    for _ in range(4):
        response = client.post(reverse("admin:login"), {
            "username": "unknown-staff-user",
            "password": "incorrect-password",
            "next": "/admin/",
        })
        statuses.append(response.status_code)

    assert 429 in statuses
