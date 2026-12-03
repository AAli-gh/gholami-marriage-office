import secrets
import string
import uuid

from django.db import models
from django.db.models import Q


def generate_tracking_code():
    alphabet = string.ascii_uppercase + string.digits
    return "GH-" + "".join(secrets.choice(alphabet) for _ in range(20))


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"
        COMPLETED = "completed", "تکمیل‌شده"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tracking_code = models.CharField(max_length=24, unique=True, default=generate_tracking_code, editable=False, db_index=True)
    full_name = models.CharField(max_length=160)
    phone_number = models.CharField(max_length=16, db_index=True)
    requested_date = models.DateField(db_index=True)
    requested_time = models.TimeField()
    confirmed_date = models.DateField(null=True, blank=True)
    confirmed_time = models.TimeField(null=True, blank=True)
    description = models.TextField(blank=True, max_length=2000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    admin_note = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("confirmed_date", "confirmed_time"),
                condition=Q(status__in=("approved", "completed")),
                name="uniq_confirmed_appointment_slot",
            ),
        ]
        indexes = [models.Index(fields=("status", "created_at"), name="appt_status_created_idx")]
        verbose_name = "درخواست نوبت"
        verbose_name_plural = "درخواست‌های نوبت"

    def __str__(self):
        return f"{self.tracking_code} · {self.get_status_display()}"


class SlotGuard(models.Model):
    """Persistent lock row; PostgreSQL serializes requests that touch the same slot."""
    slot_date = models.DateField()
    slot_time = models.TimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=("slot_date", "slot_time"), name="uniq_slot_guard")]
        verbose_name = "قفل بازهٔ زمانی"
        verbose_name_plural = "قفل‌های بازهٔ زمانی"

    def __str__(self):
        return f"{self.slot_date} {self.slot_time}"
