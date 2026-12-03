

from django import forms
from django.core.exceptions import ValidationError

from .models import DynamicForm
from home.utils.jalali import format_jalali_date, parse_jalali_date


# ============================================================
# توابع سازگاری برای فرم تنظیمات فرم‌ساز
# ============================================================
def jalali_to_gregorian(value):
    return parse_jalali_date(value)


def gregorian_to_jalali(value):
    return format_jalali_date(value)


# ============================================================
# ایجاد فرم
# ============================================================

class DynamicFormCreateForm(forms.ModelForm):

    class Meta:

        model = DynamicForm

        fields = [
            "title",
            "description",
            "success_message",
            "max_submissions",
        ]

        widgets = {

            "title": forms.TextInput(),

            "description": forms.Textarea(),

            "success_message": forms.Textarea(),

            "max_submissions": forms.NumberInput(
                attrs={"min": 1}
            ),

        }


# ============================================================
# تنظیمات فرم
# ============================================================

class DynamicFormSettingsForm(forms.ModelForm):

    start_date = forms.CharField(
        required=False,
        label="تاریخ شروع (شمسی)",
        widget=forms.TextInput(
            attrs={
                "placeholder": "۱۴۰۵/۰۹/۰۷",
                "autocomplete": "off",
                "inputmode": "numeric",
            }
        )
    )

    end_date = forms.CharField(
        required=False,
        label="تاریخ پایان (شمسی)",
        widget=forms.TextInput(
            attrs={
                "placeholder": "۱۴۰۵/۰۹/۳۰",
                "autocomplete": "off",
                "inputmode": "numeric",
            }
        )
    )

    class Meta:

        model = DynamicForm

        fields = [
            "title",
            "description",
            "success_message",
            "max_submissions",
            "start_date",
            "end_date",
        ]

        widgets = {

            "title": forms.TextInput(),

            "description": forms.Textarea(),

            "success_message": forms.Textarea(),

            "max_submissions": forms.NumberInput(
                attrs={"min": 1}
            ),

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:

            self.initial["start_date"] = gregorian_to_jalali(
                self.instance.start_date
            )

            self.initial["end_date"] = gregorian_to_jalali(
                self.instance.end_date
            )

    def clean_start_date(self):

        return jalali_to_gregorian(
            self.cleaned_data.get("start_date", "")
        )

    def clean_end_date(self):

        return jalali_to_gregorian(
            self.cleaned_data.get("end_date", "")
        )

    def clean(self):

        cleaned_data = super().clean()

        start_date = cleaned_data.get("start_date")

        end_date = cleaned_data.get("end_date")

        if (
            start_date
            and end_date
            and end_date < start_date
        ):

            self.add_error(
                "end_date",
                "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."
            )

        return cleaned_data
