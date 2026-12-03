
from django import forms
from home.forms import JalaliDateField
from .models import Student, StudentGroup
from .models import (
    Student,
    StudentGroup,
    CounselingSession,
)
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


# --------------------------------------------------
# فرم ثبت دانش‌آموز
# --------------------------------------------------

class StudentCreateForm(forms.ModelForm):

    class Meta:
        model = Student

        fields = (
            "first_name",
            "last_name",
            "group",
            "phone",
            "parent_phone_1",
            "parent_phone_2",
            "status_note",
        )

        widgets = {
            "first_name": forms.TextInput(
                attrs={
                    "placeholder": "نام دانش‌آموز"
                }
            ),

            "last_name": forms.TextInput(
                attrs={
                    "placeholder": "نام خانوادگی"
                }
            ),

            "group": forms.Select(),

            "phone": forms.TextInput(
                attrs={
                    "placeholder": "شماره تماس دانش‌آموز"
                }
            ),

            "parent_phone_1": forms.TextInput(
                attrs={
                    "placeholder": "شماره تماس والد اول"
                }
            ),

            "parent_phone_2": forms.TextInput(
                attrs={
                    "placeholder": "شماره تماس والد دوم"
                }
            ),

            "status_note": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "وضعیت تحصیلی، رفتاری، شرایط خانوادگی، نقاط قوت و نکات مهم درباره دانش‌آموز را بنویسید..."
                }
            ),
        }

        labels = {
            "status_note": "وضعیت و توضیحات دانش‌آموز",
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["group"].queryset = StudentGroup.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["group"].empty_label = "انتخاب گروه"


# --------------------------------------------------
# فرم مدیریت گروه‌ها
# --------------------------------------------------

class StudentGroupForm(forms.ModelForm):

    class Meta:
        model = StudentGroup

        fields = (
            "name",
            "is_active",
        )

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "مثلاً نوجوانان"
                }
            ),

            "is_active": forms.CheckboxInput(),
        }


# --------------------------------------------------
# فرم ثبت جلسه مشاوره
# --------------------------------------------------

class CounselingSessionForm(forms.ModelForm):

    date = JalaliDateField(label="تاریخ جلسه", required=True)

    class Meta:
        model = CounselingSession

        fields = [
            "student",
            "date",
            "summary",
        ]

        widgets = {
            "student": forms.Select(
                attrs={
                    "class": "form-control"
                }
            ),

            "summary": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 6,
                    "placeholder": "خلاصه جلسه مشاوره را بنویسید..."
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):

        super().__init__(*args, **kwargs)

        if user and user.is_superuser:
            students = Student.objects.all()

        elif user and user.is_authenticated:
            students = Student.objects.filter(coach=user)

        else:
            students = Student.objects.none()

        self.fields["student"].queryset = students.order_by(
            "first_name",
            "last_name"
        )
from django import forms
from .models import Student


class StudentUpdateForm(forms.ModelForm):

    class Meta:
        model = Student

        fields = [
            "first_name",
            "last_name",
            "group",
            "phone",
            "parent_phone_1",
            "parent_phone_2",
            "is_active",
        ]

        widgets = {
            "first_name": forms.TextInput(attrs={
                "placeholder": "نام دانش‌آموز"
            }),
            "last_name": forms.TextInput(attrs={
                "placeholder": "نام خانوادگی دانش‌آموز"
            }),
            "group": forms.Select(),
            "phone": forms.TextInput(attrs={
                "placeholder": "شماره تماس دانش‌آموز"
            }),
            "parent_phone_1": forms.TextInput(attrs={
                "placeholder": "شماره تماس والد اول"
            }),
            "parent_phone_2": forms.TextInput(attrs={
                "placeholder": "شماره تماس والد دوم"
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # نمایش تمام گروه‌ها، حتی گروه‌های غیرفعال
        self.fields["group"].queryset = StudentGroup.objects.all()

        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "student-edit-checkbox"
            else:
                field.widget.attrs["class"] = "student-edit-control"


# ==================================================
# فرم ساخت حساب کاربری دانش‌آموز
# ==================================================

class StudentPortalCreateForm(forms.Form):

    username = forms.CharField(
        max_length=150,
        label="نام کاربری",
        widget=forms.TextInput(attrs={
            "placeholder": "نام کاربری دانش‌آموز",
            "autocomplete": "username",
        })
    )

    password1 = forms.CharField(
        label="رمز عبور",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "placeholder": "رمز عبور اولیه",
            "autocomplete": "new-password",
        })
    )

    password2 = forms.CharField(
        label="تکرار رمز عبور",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "placeholder": "تکرار رمز عبور",
            "autocomplete": "new-password",
        })
    )

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.student = student

    def clean_username(self):

        username = self.cleaned_data["username"].strip()

        User = get_user_model()

        if User.objects.filter(
            username__iexact=username
        ).exists():

            raise forms.ValidationError(
                "این نام کاربری قبلاً استفاده شده است."
            )

        return username

    def clean(self):

        cleaned_data = super().clean()

        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        username = cleaned_data.get("username")

        if password1 and password2:

            if password1 != password2:

                self.add_error(
                    "password2",
                    "رمزهای عبور با یکدیگر مطابقت ندارند."
                )

            elif username:

                User = get_user_model()

                user = User(
                    username=username,
                    first_name=self.student.first_name if self.student else "",
                    last_name=self.student.last_name if self.student else "",
                )

                try:
                    validate_password(password1, user=user)

                except ValidationError as error:

                    self.add_error("password1", error)

        return cleaned_data

# ==================================================
# فرم تعیین رمز موقت توسط مربی
# ==================================================

class StudentPortalPasswordResetForm(forms.Form):

    password1 = forms.CharField(
        label="رمز موقت جدید",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
            "placeholder": "رمز موقت قوی وارد کنید",
        })
    )

    password2 = forms.CharField(
        label="تکرار رمز موقت",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
            "placeholder": "رمز موقت را دوباره وارد کنید",
        })
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if not password1 or not password2:
            return cleaned_data

        if password1 != password2:
            self.add_error(
                "password2",
                "رمزهای عبور با یکدیگر مطابقت ندارند."
            )
            return cleaned_data

        try:
            validate_password(password1, user=self.user)
        except ValidationError as error:
            self.add_error("password1", error)

        return cleaned_data


# ==================================================
# فرم تغییر رمز توسط خود دانش‌آموز
# ==================================================

class StudentPortalPasswordChangeForm(forms.Form):

    current_password = forms.CharField(
        label="رمز فعلی یا موقت",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "current-password",
            "placeholder": "رمز فعلی یا موقت را وارد کنید",
        })
    )

    new_password1 = forms.CharField(
        label="رمز عبور جدید",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
            "placeholder": "رمز شخصی جدید را وارد کنید",
        })
    )

    new_password2 = forms.CharField(
        label="تکرار رمز عبور جدید",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
            "placeholder": "رمز جدید را دوباره وارد کنید",
        })
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_current_password(self):
        current_password = self.cleaned_data.get("current_password")
        if self.user and current_password and not self.user.check_password(current_password):
            raise forms.ValidationError("رمز فعلی صحیح نیست.")
        return current_password

    def clean(self):
        cleaned_data = super().clean()
        new_password1 = cleaned_data.get("new_password1")
        new_password2 = cleaned_data.get("new_password2")

        if not new_password1 or not new_password2:
            return cleaned_data

        if new_password1 != new_password2:
            self.add_error(
                "new_password2",
                "رمزهای عبور جدید با یکدیگر مطابقت ندارند."
            )
            return cleaned_data

        if self.user and self.user.check_password(new_password1):
            self.add_error(
                "new_password1",
                "رمز جدید باید با رمز فعلی متفاوت باشد."
            )
            return cleaned_data

        try:
            validate_password(new_password1, user=self.user)
        except ValidationError as error:
            self.add_error("new_password1", error)

        return cleaned_data
