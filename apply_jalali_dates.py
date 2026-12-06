#!/usr/bin/env python3
"""Apply the first Jalali-date integration pass to the Rooyesh Django repo.

Run from the root of a clean/local clone:
    python apply_jalali_dates.py

The script validates every expected source snippet before writing anything.
It keeps all DateField/DateTimeField values Gregorian in the database.
"""
from pathlib import Path
import sys

ROOT = Path.cwd()

NEW_FILES = {
    "home/utils/__init__.py": "",
    "home/utils/jalali.py": r'''"""Shared date helpers for the Rooyesh project.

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
''',
    "home/forms.py": r'''"""Reusable form fields and widgets for Jalali date input."""
from datetime import date, datetime

from django import forms

from home.utils.jalali import format_jalali_date, parse_jalali_date


class JalaliDateInput(forms.TextInput):
    input_type = "text"

    def __init__(self, attrs=None):
        default_attrs = {
            "placeholder": "۱۴۰۵/۰۹/۱۲",
            "inputmode": "numeric",
            "autocomplete": "off",
            "class": "jalali-date-input",
            "dir": "ltr",
        }
        default_attrs.update(attrs or {})
        super().__init__(attrs=default_attrs)

    def format_value(self, value):
        if isinstance(value, (date, datetime)):
            return format_jalali_date(value)
        return super().format_value(value)


class JalaliDateField(forms.DateField):
    widget = JalaliDateInput

    def to_python(self, value):
        if value in self.empty_values:
            return None
        return parse_jalali_date(value)
''',
    "home/templatetags/__init__.py": "",
    "home/templatetags/jalali.py": r'''"""Template filters for Jalali date presentation."""
from django import template

from home.utils.jalali import format_jalali_date

register = template.Library()


@register.filter(name="jalali_date")
def jalali_date(value, date_format="%Y/%m/%d"):
    """Render date/datetime values as Jalali dates with Persian digits."""
    if value in (None, ""):
        return ""
    try:
        return format_jalali_date(value, date_format=date_format)
    except (TypeError, ValueError, OverflowError):
        return value
''',
}

# For each existing file: (old snippet, replacement, expected occurrences).
PATCHES = {
    "formbuilder/forms.py": [
        ("import re\nimport jdatetime\n", "", 1),
        (
            "from .models import DynamicForm\n",
            "from .models import DynamicForm\nfrom home.utils.jalali import format_jalali_date, parse_jalali_date\n",
            1,
        ),
        (
            '''# ============================================================
# تبدیل ارقام فارسی و عربی به انگلیسی
# ============================================================

def normalize_digits(value):

    return str(value).translate(
        str.maketrans(
            "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
            "01234567890123456789"
        )
    )


# ============================================================
# تبدیل تاریخ شمسی به میلادی
# ============================================================

def jalali_to_gregorian(value):

    if not value:
        return None

    value = normalize_digits(value.strip())

    value = value.replace("-", "/")

    match = re.fullmatch(
        r"(\\d{4})/(\\d{1,2})/(\\d{1,2})",
        value
    )

    if not match:
        raise ValidationError(
            "تاریخ را به شکل ۱۴۰۵/۰۹/۰۷ وارد کنید."
        )

    year, month, day = map(int, match.groups())

    try:

        return jdatetime.date(
            year,
            month,
            day
        ).togregorian()

    except ValueError:

        raise ValidationError(
            "تاریخ شمسی واردشده معتبر نیست."
        )


# ============================================================
# نمایش تاریخ میلادی به شمسی
# ============================================================

def gregorian_to_jalali(value):

    if not value:
        return ""

    jalali_date = jdatetime.date.fromgregorian(
        date=value
    )

    result = jalali_date.strftime("%Y/%m/%d")

    return normalize_digits(result).translate(
        str.maketrans(
            "0123456789",
            "۰۱۲۳۴۵۶۷۸۹"
        )
    )
''',
            '''# ============================================================
# توابع سازگاری برای فرم تنظیمات فرم‌ساز
# ============================================================
def jalali_to_gregorian(value):
    return parse_jalali_date(value)


def gregorian_to_jalali(value):
    return format_jalali_date(value)
''',
            1,
        ),
    ],
    "students/forms.py": [
        (
            "from django import forms\nfrom .models import Student, StudentGroup\n",
            "from django import forms\nfrom home.forms import JalaliDateField\nfrom .models import Student, StudentGroup\n",
            1,
        ),
        (
            "class CounselingSessionForm(forms.ModelForm):\n\n    class Meta:",
            "class CounselingSessionForm(forms.ModelForm):\n\n    date = JalaliDateField(label=\"تاریخ جلسه\", required=True)\n\n    class Meta:",
            1,
        ),
        (
            '''            "date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control"
                }
            ),

''',
            "",
            1,
        ),
    ],
    "students/views.py": [
        ("from datetime import datetime\n", "", 1),
        (
            "from django.utils import timezone\n",
            "from django.utils import timezone\nfrom django.core.exceptions import ValidationError\nfrom home.utils.jalali import parse_jalali_date\n",
            1,
        ),
        (
            '''            attendance_date = datetime.strptime(
                attendance_date,
                "%Y-%m-%d"
            ).date()
''',
            "            attendance_date = parse_jalali_date(attendance_date)\n",
            1,
        ),
        (
            "except (TypeError, ValueError):\n",
            "except (TypeError, ValueError, ValidationError):\n",
            1,
        ),
    ],
    "formbuilder/views.py": [
        (
            "from django.views.decorators.http import require_POST\n",
            "from django.views.decorators.http import require_POST\nfrom home.utils.jalali import parse_jalali_date\n",
            1,
        ),
        (
            '''            if name in ["required", "is_active"]:
                value = parse_boolean(value)

            else:

                model_field = FormField._meta.get_field(name)
''',
            '''            if name in ["required", "is_active"]:
                value = parse_boolean(value)

            elif name in ["min_date", "max_date"]:
                value = parse_jalali_date(value) if value else None

            else:
                model_field = FormField._meta.get_field(name)
''',
            1,
        ),
    ],
    "students/templates/students/attendance_create.html": [
        (
            '{% extends "base.html" %}\n',
            '{% extends "base.html" %}\n{% load jalali %}\n',
            1,
        ),
        (
            '''                        <input
                            type="date"
                            name="date"
                            id="date"
                            value="{{ today|date:'Y-m-d' }}"
                            required
                        >''',
            '''                        <input
                            type="text"
                            name="date"
                            id="date"
                            class="jalali-date-input"
                            placeholder="۱۴۰۵/۰۹/۱۲"
                            inputmode="numeric"
                            autocomplete="off"
                            value="{{ today|jalali_date }}"
                            required
                        >''',
            1,
        ),
    ],
    "students/templates/students/counseling_session_detail.html": [
        ('{% extends "base.html" %}\n', '{% extends "base.html" %}\n{% load jalali %}\n', 1),
        ('{{ session.date|date:"Y/m/d" }}', '{{ session.date|jalali_date }}', 1),
        ('{{ session.created_at|date:"Y/m/d - H:i" }}', '{{ session.created_at|jalali_date:"%Y/%m/%d - %H:%M" }}', 1),
    ],
    "students/templates/students/counseling_session_list.html": [
        ('{% extends "base.html" %}\n', '{% extends "base.html" %}\n{% load jalali %}\n', 1),
        ('{{ session.date|date:"Y/m/d" }}', '{{ session.date|jalali_date }}', 1),
    ],
    "students/templates/students/student_detail.html": [
        ('{% extends "base.html" %}\n', '{% extends "base.html" %}\n{% load jalali %}\n', 1),
        ('{{ attendance.date }}', '{{ attendance.date|jalali_date }}', 1),
    ],
    "students/templates/students/portal/dashboard.html": [
        ('{% extends "base.html" %}\n', '{% extends "base.html" %}\n{% load jalali %}\n', 1),
        ('{{ attendance.date }}', '{{ attendance.date|jalali_date }}', 1),
    ],
    "finance/templates/finance/student_finance.html": [
        ('<!DOCTYPE html>\n', '{% load jalali %}\n<!DOCTYPE html>\n', 1),
        ('{{ charge.created_at|date:"Y/m/d" }}', '{{ charge.created_at|jalali_date }}', 1),
        ('{{ payment.created_at|date:"Y/m/d - H:i" }}', '{{ payment.created_at|jalali_date:"%Y/%m/%d - %H:%M" }}', 1),
    ],
    "formbuilder/templates/formbuilder/builder.html": [
        ('<!DOCTYPE html>\n', '{% load jalali %}\n<!DOCTYPE html>\n', 1),
        (
            '''<input type="date" name="min_date" value="{{ field.min_date|date:'Y-m-d' }}">''',
            '''<input type="text" name="min_date" class="jalali-date-input" placeholder="۱۴۰۵/۰۹/۱۲" value="{{ field.min_date|jalali_date }}">''',
            1,
        ),
        (
            '''<input type="date" name="max_date" value="{{ field.max_date|date:'Y-m-d' }}">''',
            '''<input type="text" name="max_date" class="jalali-date-input" placeholder="۱۴۰۵/۰۹/۱۲" value="{{ field.max_date|jalali_date }}">''',
            1,
        ),
    ],
}


def require_file(path: str) -> Path:
    candidate = ROOT / path
    if not candidate.is_file():
        raise FileNotFoundError(f"فایل پیدا نشد: {path}")
    return candidate


def apply_replacements(path: str, original: str, replacements):
    updated = original
    for old, new, expected_count in replacements:
        actual_count = updated.count(old)
        if actual_count != expected_count:
            raise RuntimeError(
                f"در {path} قطعهٔ مورد انتظار دقیقاً {expected_count} بار پیدا نشد؛ "
                f"تعداد فعلی: {actual_count}. هیچ فایلی هنوز تغییر نکرده است."
            )
        updated = updated.replace(old, new)
    return updated


def main():
    planned = {}

    # Preflight all existing files and all replacement counts before writing.
    for path, replacements in PATCHES.items():
        file_path = require_file(path)
        original = file_path.read_text(encoding="utf-8-sig")
        planned[path] = apply_replacements(path, original, replacements)

    for path in NEW_FILES:
        if (ROOT / path).exists():
            raise FileExistsError(
                f"فایل جدید از قبل وجود دارد: {path}. برای جلوگیری از بازنویسی متوقف شد."
            )

    # Only after successful preflight do we write files.
    for path, content in NEW_FILES.items():
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    for path, content in planned.items():
        (ROOT / path).write_text(content, encoding="utf-8")

    print("تغییرات پایهٔ تاریخ شمسی با موفقیت اعمال شد.")
    print(f"فایل‌های جدید: {len(NEW_FILES)}")
    print(f"فایل‌های اصلاح‌شده: {len(planned)}")
    print("گام بعد: python manage.py check و تست فرم ثبت حضور و غیاب/مشاوره/مالی.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        sys.exit(1)
