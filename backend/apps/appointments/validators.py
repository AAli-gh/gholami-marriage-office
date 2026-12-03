import re

from django.core.exceptions import ValidationError

from apps.appointments.jalali import normalize_digits


def normalize_iranian_mobile(value):
    value = normalize_digits(value)
    value = re.sub(r"[\s()\-]", "", value)
    if value.startswith("+98"):
        value = "0" + value[3:]
    elif value.startswith("0098"):
        value = "0" + value[4:]
    if not re.fullmatch(r"09\d{9}", value):
        raise ValidationError("شماره موبایل معتبر وارد کنید.")
    return value
