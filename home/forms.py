"""Reusable form fields and widgets for Jalali date input."""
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
