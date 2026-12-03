from datetime import datetime, timedelta

from django.utils import timezone

from apps.appointments.jalali import to_jalali_string
from apps.appointments.models import Appointment
from apps.office.models import OfficeClosure, OfficeProfile, WorkingHours


ACTIVE_STATUSES = (Appointment.Status.APPROVED, Appointment.Status.COMPLETED)


def date_in_booking_window(day):
    today = timezone.localdate()
    office = OfficeProfile.objects.filter(pk=1).first()
    window = office.booking_window_days if office else 90
    return today <= day <= today + timedelta(days=window)


def available_times(day, *, exclude_appointment_id=None):
    if not date_in_booking_window(day) or OfficeClosure.objects.filter(date=day).exists():
        return []
    hours = WorkingHours.objects.filter(weekday=day.weekday(), is_open=True).first()
    if not hours or hours.slot_minutes < 1:
        return []
    booked = Appointment.objects.filter(
        confirmed_date=day,
        status__in=ACTIVE_STATUSES,
    )
    if exclude_appointment_id:
        booked = booked.exclude(pk=exclude_appointment_id)
    occupied = set(booked.values_list("confirmed_time", flat=True))
    current = datetime.combine(day, hours.opens_at)
    closing = datetime.combine(day, hours.closes_at)
    now = timezone.localtime()
    slots = []
    while current + timedelta(minutes=hours.slot_minutes) <= closing:
        slot = current.time()
        if (day != now.date() or current > now.replace(tzinfo=None)) and slot not in occupied:
            slots.append(slot)
        current += timedelta(minutes=hours.slot_minutes)
    return slots


def slot_is_available(day, time, *, exclude_appointment_id=None):
    return time in available_times(day, exclude_appointment_id=exclude_appointment_id)


def slot_payload(day, times):
    return {"date": to_jalali_string(day), "slots": [{"time": value.strftime("%H:%M"), "label": value.strftime("%H:%M")} for value in times]}
