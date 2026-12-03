"""Shared date helpers for the Rooyesh project.

Database values remain Gregorian; only user-facing input/output is Jalali.
"""
from datetime import date, datetime
import re

import jdatetime
from django.core.exceptions import ValidationError
from django.utils import timezone


_DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)
_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_DATE_RE = re.compile(r"^(\d{4})[/-](\d{1,2})[/-](\d{1,2})$")


def normalize_digits(value):
    """Convert Persian and Arabic-Indic digits to ASCII digits."""
    return str(value).translate(_DIGIT_TRANSLATION)


def format_jalali_date(value, date_format="%Y/%m/%d", persian_digits=True):
    """Format a Python date/datetime as a Jalali date string."""
    if value in (None, ""):
        return ""

    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        jalali_value = jdatetime.datetime.fromgregorian(
            datetime=value.replace(tzinfo=None)
        )
    elif isinstance(value, date):
        jalali_value = jdatetime.date.fromgregorian(date=value)
    else:
        return str(value)

    result = jalali_value.strftime(date_format)
    if persian_digits:
        result = result.translate(_PERSIAN_DIGITS)
    return result


def parse_jalali_date(value):
    """Parse a Jalali date string into a Gregorian datetime.date.

    ISO Gregorian dates (YYYY-MM-DD) are also accepted for compatibility
    with existing browser submissions and integrations.
    """
    if value in (None, ""):
        return None

    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    normalized = normalize_digits(value).strip().replace(".", "/")
    match = _DATE_RE.fullmatch(normalized)
    if not match:
        raise ValidationError(
            "تاریخ را به شکل ۱۴۰۵/۰۹/۱۲ وارد کنید.",
            code="invalid",
        )

    year, month, day = map(int, match.groups())

    try:
        # Keep compatibility with HTML date inputs and older clients.
        if "-" in normalized and year >= 1700:
            return date(year, month, day)
        return jdatetime.date(year, month, day).togregorian()
    except (ValueError, OverflowError):
        raise ValidationError(
            "تاریخ واردشده معتبر نیست.",
            code="invalid",
        )
