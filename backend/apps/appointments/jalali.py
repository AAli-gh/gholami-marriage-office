import re

import jdatetime
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_date


_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def normalize_digits(value):
    return str(value).translate(_DIGITS)


def parse_api_date(value):
    """Parse ISO Gregorian dates and YYYY-MM-DD Jalali dates (years below 1700)."""
    if not isinstance(value, str):
        raise ValidationError("تاریخ معتبر وارد کنید.")
    normalized = normalize_digits(value.strip())
    if not re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", normalized):
        raise ValidationError("قالب تاریخ باید YYYY-MM-DD باشد.")
    year, month, day = (int(part) for part in normalized.split("-"))
    try:
        if year < 1700:
            return jdatetime.date(year, month, day).togregorian()
        parsed = parse_date(f"{year:04d}-{month:02d}-{day:02d}")
        if parsed is None:
            raise ValueError
        return parsed
    except (ValueError, OverflowError) as exc:
        raise ValidationError("تاریخ واردشده معتبر نیست.") from exc


def to_jalali_string(value):
    return jdatetime.date.fromgregorian(date=value).strftime("%Y-%m-%d")
