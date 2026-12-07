from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from home.utils.jalali import parse_jalali_date

from .models import AshbahMember, Task


class MemberCreateForm(forms.ModelForm):
    password = forms.CharField(label="رمز عبور اولیه", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    class Meta:
        model = AshbahMember
        fields = ["full_name", "username"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "نام و نام خانوادگی عضو"}),
            "username": forms.TextInput(attrs={"placeholder": "نام کاربری ورود"}),
        }

    def clean_username(self):
        username = self.cleaned_data["username"].strip().casefold()
        if AshbahMember.objects.filter(username__iexact=username).exists():
            raise ValidationError("این نام کاربری قبلاً در اشباح ثبت شده است.")
        return username

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self, commit=True):
        member = super().save(commit=False)
        member.set_password(self.cleaned_data["password"])
        member.must_change_password = True
        if commit:
            member.save()
        return member


class TaskCreateForm(forms.ModelForm):
    due_date = forms.CharField(
        label="مهلت انجام (تاریخ شمسی)",
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "مثلاً ۱۴۰۵/۰۹/۱۶",
            "inputmode": "numeric",
            "autocomplete": "off",
        }),
    )
    checklist_items = forms.CharField(
        label="موارد چک‌لیست", required=False,
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "هر مورد را در یک خط بنویسید"}),
        help_text="برای تسک تیک‌دار، هر مورد را در یک خط جداگانه وارد کنید.",
    )

    class Meta:
        model = Task
        fields = ["member", "title", "description", "task_type", "due_date"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "مثلاً برنامه امروز"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "توضیحات و راهنمای انجام تسک..."}),
            "due_date": forms.TextInput(attrs={"placeholder": "مثلاً ۱۴۰۵/۰۹/۱۶", "inputmode": "numeric"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["member"].queryset = AshbahMember.objects.filter(is_active=True).order_by("full_name")

    def clean_due_date(self):
        raw_value = (self.cleaned_data.get("due_date") or "").strip()
        if not raw_value:
            return None
        try:
            return parse_jalali_date(raw_value)
        except ValidationError as exc:
            raise ValidationError(exc.messages)

    def clean_checklist_items(self):
        raw = self.cleaned_data.get("checklist_items", "")
        return [line.strip() for line in raw.splitlines() if line.strip()]

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("task_type") == Task.CHECKLIST and not cleaned.get("checklist_items"):
            self.add_error("checklist_items", "برای تسک تیک‌دار حداقل یک مورد وارد کنید.")
        return cleaned


class MemberPasswordChangeForm(forms.Form):
    current_password = forms.CharField(label="رمز فعلی", widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    new_password1 = forms.CharField(label="رمز جدید", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    new_password2 = forms.CharField(label="تکرار رمز جدید", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, *args, member=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.member = member

    def clean_current_password(self):
        value = self.cleaned_data["current_password"]
        if not self.member or not self.member.check_password(value):
            raise ValidationError("رمز عبور فعلی درست نیست.")
        return value

    def clean_new_password1(self):
        value = self.cleaned_data["new_password1"]
        validate_password(value)
        return value

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("new_password1") and cleaned.get("new_password2") and cleaned["new_password1"] != cleaned["new_password2"]:
            self.add_error("new_password2", "تکرار رمز با رمز جدید مطابقت ندارد.")
        if cleaned.get("new_password1") and cleaned.get("current_password") and cleaned["new_password1"] == cleaned["current_password"]:
            self.add_error("new_password1", "رمز جدید باید با رمز فعلی متفاوت باشد.")
        return cleaned
