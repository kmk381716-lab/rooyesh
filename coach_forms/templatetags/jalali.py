from django import template
from home.utils.jalali import format_jalali_date

register = template.Library()


@register.filter
def jalali(value):
    return format_jalali_date(value) if value else ""
