from django.contrib.auth.models import AbstractUser
from django.db import models


class StaffUser(AbstractUser):
    class Role(models.TextChoices):
        MANAGER = "manager", "مدیر"
        STAFF = "staff", "کارمند"

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.STAFF)
    display_name = models.CharField(max_length=120, blank=True)

    @property
    def is_manager(self):
        return self.is_active and self.is_staff and (self.is_superuser or self.role == self.Role.MANAGER)

    @property
    def staff_display_name(self):
        return self.display_name or self.get_full_name() or self.username

    def __str__(self):
        return self.staff_display_name
