from django.core.exceptions import ValidationError
from django.db import models


class RequiredDocument(models.Model):
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=80, blank=True)
    guidance_url = models.URLField(blank=True)
    source_name = models.CharField(max_length=180, blank=True)
    source_url = models.URLField(blank=True)
    verified_at = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ("sort_order", "title")
        verbose_name = "مدرک موردنیاز"
        verbose_name_plural = "مدارک موردنیاز"

    def clean(self):
        super().clean()
        if self.is_verified and not (self.source_name and self.source_url and self.verified_at):
            raise ValidationError("برای تأیید مدرک، نام منبع رسمی، پیوند منبع و تاریخ بررسی لازم است.")
        if self.is_published and not self.is_verified:
            raise ValidationError({"is_published": "مدرک تأییدنشده قابل انتشار نیست."})

    def __str__(self):
        return self.title


class FAQ(models.Model):
    question = models.CharField(max_length=240)
    answer = models.TextField()
    category = models.CharField(max_length=80, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ("sort_order", "question")
        verbose_name = "پرسش پرتکرار"
        verbose_name_plural = "پرسش‌های متداول"

    def __str__(self):
        return self.question
