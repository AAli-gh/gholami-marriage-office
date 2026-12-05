import uuid

from django.db import models


class ConsultationRequest(models.Model):
    class Topic(models.TextChoices):
        CIVIL = "civil", "دعاوی حقوقی"
        CRIMINAL = "criminal", "دعاوی کیفری"
        PROPERTY = "property", "حقوق ملکی"
        FAMILY = "family", "حقوق خانواده"
        CONTRACTS = "contracts", "قراردادها"
        BUSINESS = "business", "حقوق تجاری"
        OTHER = "other", "سایر موضوعات"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        CONTACTED = "contacted", "تماس گرفته شد"
        CLOSED = "closed", "بسته‌شده"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=16)
    topic = models.CharField(max_length=16, choices=Topic.choices)
    message = models.TextField(blank=True, max_length=1000)
    consented_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "created_at"), name="consult_status_created_idx")]
        verbose_name = "درخواست مشاوره"
        verbose_name_plural = "درخواست‌های مشاوره"

    def can_transition_to(self, target_status):
        allowed = {
            self.Status.PENDING: {self.Status.PENDING, self.Status.CONTACTED, self.Status.CLOSED},
            self.Status.CONTACTED: {self.Status.CONTACTED, self.Status.CLOSED},
            self.Status.CLOSED: {self.Status.CLOSED},
        }
        return target_status in allowed[self.status]

    def __str__(self):
        return f"{self.get_topic_display()} · {self.created_at:%Y-%m-%d}"
