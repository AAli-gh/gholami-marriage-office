from django.conf import settings
from django.db import models


class SMSMessage(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "در صف"
        SENT = "sent", "ارسال‌شده"
        FAILED = "failed", "ناموفق"
        SKIPPED = "skipped", "غیرفعال"

    phone_number = models.CharField(max_length=16)
    template = models.CharField(max_length=80)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.QUEUED)
    provider_reference = models.CharField(max_length=160, blank=True)
    error_summary = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "پیامک"
        verbose_name_plural = "پیامک‌ها"

    def __str__(self):
        return f"{self.template} · {self.get_status_display()}"
