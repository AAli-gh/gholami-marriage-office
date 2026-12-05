from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class OfficeProfile(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    display_name = models.CharField(max_length=180, default="دفتر وکالت غلامی")
    address = models.TextField(blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    working_hours_note = models.CharField(max_length=220, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    booking_window_days = models.PositiveSmallIntegerField(default=90, validators=[MinValueValidator(1), MaxValueValidator(365)])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "اطلاعات دفتر حقوقی"
        verbose_name_plural = "اطلاعات دفتر حقوقی"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.display_name


class WorkingHours(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "دوشنبه"
        TUESDAY = 1, "سه‌شنبه"
        WEDNESDAY = 2, "چهارشنبه"
        THURSDAY = 3, "پنج‌شنبه"
        FRIDAY = 4, "جمعه"
        SATURDAY = 5, "شنبه"
        SUNDAY = 6, "یکشنبه"

    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices, unique=True)
    opens_at = models.TimeField()
    closes_at = models.TimeField()
    slot_minutes = models.PositiveSmallIntegerField(default=60, validators=[MinValueValidator(15), MaxValueValidator(240)])
    is_open = models.BooleanField(default=True)

    class Meta:
        ordering = ("weekday",)
        verbose_name = "ساعات کاری روز هفته"
        verbose_name_plural = "ساعات کاری هفته"
        constraints = [models.CheckConstraint(condition=models.Q(closes_at__gt=models.F("opens_at")), name="office_closes_after_opening")]

    def __str__(self):
        return f"{self.get_weekday_display()} {self.opens_at:%H:%M}–{self.closes_at:%H:%M}"


class OfficeClosure(models.Model):
    date = models.DateField(unique=True)
    reason = models.CharField(max_length=180, blank=True)

    class Meta:
        ordering = ("date",)
        verbose_name = "تعطیلی دفترخانه"
        verbose_name_plural = "تعطیلی‌ها"

    def __str__(self):
        return f"تعطیلی {self.date}"
