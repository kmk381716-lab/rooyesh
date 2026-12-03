"""Template filters for Jalali date presentation."""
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
