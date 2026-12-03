import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.content.models import RequiredDocument


@pytest.mark.django_db
def test_public_documents_require_verified_source():
    RequiredDocument.objects.create(title="مدرک تأییدنشده", is_published=True, is_verified=False)
    RequiredDocument.objects.create(
        title="مدرک بدون منبع کامل", is_published=True, is_verified=True, verified_at="2026-11-14",
    )
    response = APIClient().get(reverse("api:documents"))

    assert response.status_code == 200
    assert response.data == []
