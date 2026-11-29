
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from students.models import Student
from finance.models import (
    Charge,
    MembershipFeeSetting,
    Payment,
)


class CoachCreateForm(UserCreationForm):

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
        )


class StudentSelect(forms.Select):
    """
    Select widget که شناسه گروه هر دانش‌آموز را
    به option اضافه می‌کند.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.student_group_map = {}

    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )

        student_data = self.student_group_map.get(str(value))

        if student_data and option.get("attrs") is not None:
            option["attrs"]["data-group-id"] = student_data["group_id"]

        return option


class MembershipFeeSettingForm(forms.ModelForm):

    class Meta:
        model = MembershipFeeSetting

        fields = (
            "amount",
            "is_active",
        )

        widgets = {
            "amount": forms.NumberInput(
                attrs={
                    "placeholder": "مثلاً 500000",
                    "min": "0",
                }
            ),
            "is_active": forms.CheckboxInput(),
        }


class ChargeForm(forms.ModelForm):

    class Meta:
        model = Charge

        fields = (
            "student",
            "charge_type",
            "title",
            "amount",
            "description",
        )

        widgets = {
            "student": StudentSelect(),
            "charge_type": forms.Select(),
            "title": forms.TextInput(
                attrs={
                    "placeholder": "مثلاً اردوی قم"
                }
            ),
            "amount": forms.NumberInput(
                attrs={
                    "placeholder": "مثلاً 800000",
                    "min": "1",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "placeholder": "توضیحات اختیاری",
                    "rows": 4,
                }
            ),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if user.is_superuser:
            students = Student.objects.all()
        else:
            students = Student.objects.filter(coach=user)

        students = students.select_related("group").order_by(
            "first_name",
            "last_name",
        )

        # محدود کردن دانش‌آموزان قابل انتخاب
        self.fields["student"].queryset = students
        self.fields["student"].empty_label = "انتخاب دانش‌آموز"

        # اطلاعات گروه دانش‌آموزان
        student_rows = list(students)
        group_map = {}
        groups = {}
        has_ungrouped_students = False

        for student in student_rows:
            if student.group_id is not None:
                group_id = str(student.group_id)
                group_name = student.group.name
                groups[group_id] = group_name
            else:
                group_id = "__ungrouped__"
                has_ungrouped_students = True

            group_map[str(student.pk)] = {
                "group_id": group_id,
            }

        self.fields["student"].widget.student_group_map = group_map

        self.student_groups = [
            {
                "id": group_id,
                "name": group_name,
            }
            for group_id, group_name in sorted(
                groups.items(),
                key=lambda item: item[1],
            )
        ]

        self.has_ungrouped_students = has_ungrouped_students


class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = (
            "amount",
            "description",
        )

        widgets = {
            "amount": forms.NumberInput(
                attrs={
                    "placeholder": "مثلاً 300000",
                    "min": "1",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "placeholder": "توضیحات اختیاری",
                    "rows": 3,
                }
            ),
        }

from home.models import SiteStat


class SiteStatForm(forms.ModelForm):

    class Meta:
        model = SiteStat

        fields = (
            "title",
            "value",
            "description",
            "icon",
            "is_active",
            "order",
        )

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "مثلاً تعداد اعضای کانون"
                }
            ),

            "value": forms.TextInput(
                attrs={
                    "placeholder": "مثلاً ۱۵۰"
                }
            ),

            "description": forms.TextInput(
                attrs={
                    "placeholder": "توضیح کوتاه درباره آمار"
                }
            ),

            "icon": forms.TextInput(
                attrs={
                    "placeholder": "مثلاً users یا fa-users"
                }
            ),

            "is_active": forms.CheckboxInput(),

            "order": forms.NumberInput(
                attrs={
                    "min": "0",
                    "placeholder": "ترتیب نمایش"
                }
            ),
        }
