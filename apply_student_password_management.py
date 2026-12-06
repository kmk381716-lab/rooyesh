from pathlib import Path
from datetime import datetime
import shutil
import sys

ROOT = Path(__file__).resolve().parent


def fail(message):
    print(f"خطا: {message}")
    sys.exit(1)


def load(relative):
    path = ROOT / relative
    if not path.exists():
        fail(f"فایل پیدا نشد: {relative}")
    return path.read_text(encoding="utf-8")


def replace_once(content, old, new, label):
    count = content.count(old)
    if count != 1:
        fail(f"برای تغییر {label} انتظار یک تطبیق بود، اما {count} مورد پیدا شد. هیچ فایلی تغییر نکرد.")
    return content.replace(old, new, 1)


def ensure_absent(relative):
    path = ROOT / relative
    if path.exists():
        fail(f"فایل از قبل وجود دارد: {relative}. برای جلوگیری از بازنویسی متوقف شدم.")


files = {
    "students/models.py": load("students/models.py"),
    "students/forms.py": load("students/forms.py"),
    "students/views.py": load("students/views.py"),
    "students/urls.py": load("students/urls.py"),
    "students/templates/students/student_detail.html": load("students/templates/students/student_detail.html"),
    "students/templates/students/portal/dashboard.html": load("students/templates/students/portal/dashboard.html"),
}

new_files = [
    "students/migrations/0008_student_must_change_password.py",
    "students/templates/students/portal/change_password.html",
]
for relative in new_files:
    ensure_absent(relative)

# 1) Student model: existing accounts stay unchanged (default=False).
files["students/models.py"] = replace_once(
    files["students/models.py"],
    '''    portal_user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        related_name="student_profile",
        blank=True,
        null=True,
        verbose_name="حساب کاربری دانش‌آموز"
    )
''',
    '''    portal_user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        related_name="student_profile",
        blank=True,
        null=True,
        verbose_name="حساب کاربری دانش‌آموز"
    )

    must_change_password = models.BooleanField(
        default=False,
        verbose_name="الزام به تغییر رمز عبور"
    )
''',
    "افزودن وضعیت الزام تغییر رمز به مدل دانش‌آموز",
)

# 2) Password forms.
forms_append = '''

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
'''
forms_path = "students/forms.py"
forms_end = "        return cleaned_data"
idx = files[forms_path].rfind(forms_end)
if idx < 0:
    fail("محل پایان فرم ساخت حساب دانش‌آموز در students/forms.py پیدا نشد.")
insert_at = idx + len(forms_end)
files[forms_path] = files[forms_path][:insert_at] + forms_append + files[forms_path][insert_at:]

# 3) Views: imports, initial account flow, coach reset, forced-change page and guard.
files["students/views.py"] = replace_once(
    files["students/views.py"],
    '''    authenticate,
    login as auth_login,
    logout as auth_logout,
''',
    '''    authenticate,
    login as auth_login,
    logout as auth_logout,
    update_session_auth_hash,
''',
    "وارد کردن update_session_auth_hash",
)
files["students/views.py"] = replace_once(
    files["students/views.py"],
    '''    StudentPortalCreateForm,
)
# --------------------------------------------------
# بررسی دسترسی
''',
    '''    StudentPortalCreateForm,
    StudentPortalPasswordResetForm,
    StudentPortalPasswordChangeForm,
)
# --------------------------------------------------
# بررسی دسترسی
''',
    "وارد کردن فرم‌های تغییر رمز",
)
files["students/views.py"] = replace_once(
    files["students/views.py"],
    '''            # اتصال حساب به دانش‌آموز
            student.portal_user = portal_user

            student.save(
                update_fields=["portal_user"]
            )
''',
    '''            # رمز اولیه موقت است؛ دانش‌آموز باید پس از ورود آن را عوض کند.
            student.portal_user = portal_user
            student.must_change_password = True

            student.save(
                update_fields=["portal_user", "must_change_password"]
            )
''',
    "اجباری کردن تغییر رمز پس از ساخت حساب",
)

reset_view = '''

# ==================================================
# بازنشانی رمز دانش‌آموز توسط مربی
# ==================================================

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
@require_POST
def student_portal_account_reset_password(request, student_id):

    student = get_object_or_404(
        get_coach_students(request.user).select_related("portal_user"),
        id=student_id
    )

    if not student.portal_user_id:
        messages.error(request, "ابتدا برای این دانش‌آموز حساب کاربری بسازید.")
        return redirect("students:detail", student_id=student.id)

    if student.portal_user.is_staff or student.portal_user.is_superuser:
        messages.error(request, "بازنشانی رمز حساب‌های کارکنان یا مدیران از این بخش مجاز نیست.")
        return redirect("students:detail", student_id=student.id)

    form = StudentPortalPasswordResetForm(
        request.POST,
        user=student.portal_user
    )

    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect("students:detail", student_id=student.id)

    with transaction.atomic():
        student = get_object_or_404(
            get_coach_students(request.user).select_for_update().select_related("portal_user"),
            id=student_id
        )

        if not student.portal_user_id:
            messages.error(request, "حساب کاربری این دانش‌آموز وجود ندارد.")
            return redirect("students:detail", student_id=student.id)

        if student.portal_user.is_staff or student.portal_user.is_superuser:
            messages.error(request, "بازنشانی رمز حساب‌های کارکنان یا مدیران از این بخش مجاز نیست.")
            return redirect("students:detail", student_id=student.id)

        student.portal_user.set_password(form.cleaned_data["password1"])
        student.portal_user.save(update_fields=["password"])

        student.must_change_password = True
        student.save(update_fields=["must_change_password"])

    messages.success(
        request,
        "رمز موقت تنظیم شد. دانش‌آموز پس از ورود باید رمز شخصی جدیدی انتخاب کند."
    )
    return redirect("students:detail", student_id=student.id)
'''
files["students/views.py"] = replace_once(
    files["students/views.py"],
    "\n\n# --------------------------------------------------\n# ثبت حضور و غیاب\n",
    reset_view + "\n\n# --------------------------------------------------\n# ثبت حضور و غیاب\n",
    "افزودن ویوی بازنشانی رمز توسط مربی",
)

# Existing authenticated student: route to forced change page when needed.
files["students/views.py"] = replace_once(
    files["students/views.py"],
    '''        ):
            return redirect("students:portal_dashboard")

    if request.method == "POST":
''',
    '''        ):
            if student.must_change_password:
                return redirect("students:portal_change_password")
            return redirect("students:portal_dashboard")

    if request.method == "POST":
''',
    "هدایت حساب واردشده به صفحه تغییر رمز در صورت نیاز",
)
files["students/views.py"] = replace_once(
    files["students/views.py"],
    '''                auth_login(request, user)

                return redirect("students:portal_dashboard")
''',
    '''                auth_login(request, user)

                if student.must_change_password:
                    return redirect("students:portal_change_password")

                return redirect("students:portal_dashboard")
''',
    "هدایت پس از ورود با رمز موقت",
)

change_view = '''

# --------------------------------------------------
# تغییر رمز توسط خود دانش‌آموز
# --------------------------------------------------

def student_portal_change_password(request):

    if not request.user.is_authenticated:
        return redirect("students:portal_login")

    if request.user.is_staff or request.user.is_superuser:
        return HttpResponseForbidden(
            "این صفحه فقط برای حساب دانش‌آموزان است."
        )

    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return HttpResponseForbidden(
            "این حساب به هیچ دانش‌آموزی متصل نیست."
        )

    if not request.user.is_active or not student.is_active:
        auth_logout(request)
        messages.error(request, "حساب کاربری شما غیرفعال است.")
        return redirect("students:portal_login")

    if request.method == "POST":
        form = StudentPortalPasswordChangeForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():
            with transaction.atomic():
                request.user.set_password(form.cleaned_data["new_password1"])
                request.user.save(update_fields=["password"])

                student.must_change_password = False
                student.save(update_fields=["must_change_password"])

            # پس از تغییر رمز، نشست فعلی دانش‌آموز حفظ می‌شود.
            update_session_auth_hash(request, request.user)
            messages.success(request, "رمز عبور شما با موفقیت تغییر کرد.")
            return redirect("students:portal_dashboard")
    else:
        form = StudentPortalPasswordChangeForm(user=request.user)

    return render(
        request,
        "students/portal/change_password.html",
        {
            "form": form,
            "student": student,
        }
    )
'''
files["students/views.py"] = replace_once(
    files["students/views.py"],
    "\n\n# --------------------------------------------------\n# کنترل دسترسی اختصاصی دانش‌آموز\n",
    change_view + "\n\n# --------------------------------------------------\n# کنترل دسترسی اختصاصی دانش‌آموز\n",
    "افزودن صفحه تغییر رمز دانش‌آموز",
)

files["students/views.py"] = replace_once(
    files["students/views.py"],
    '''            return redirect("students:portal_login")

        request.student = student
''',
    '''            return redirect("students:portal_login")

        # تا زمان تعیین رمز شخصی، دسترسی به بخش‌های پنل مسدود است.
        if student.must_change_password:
            return redirect("students:portal_change_password")

        request.student = student
''',
    "اجبار تغییر رمز قبل از دسترسی به پنل",
)

# 4) URLs.
files["students/urls.py"] = replace_once(
    files["students/urls.py"],
    '''    path(
        "<int:student_id>/portal-account/create/",
        views.student_portal_account_create,
        name="portal_account_create"
    ),
''',
    '''    path(
        "<int:student_id>/portal-account/create/",
        views.student_portal_account_create,
        name="portal_account_create"
    ),
    path(
        "<int:student_id>/portal-account/reset-password/",
        views.student_portal_account_reset_password,
        name="portal_account_reset_password"
    ),
''',
    "افزودن مسیر بازنشانی رمز مربی",
)
files["students/urls.py"] = replace_once(
    files["students/urls.py"],
    '''    path(
        "portal/",
        views.student_portal_dashboard,
        name="portal_dashboard"
    ),
''',
    '''    path(
        "portal/change-password/",
        views.student_portal_change_password,
        name="portal_change_password"
    ),

    path(
        "portal/",
        views.student_portal_dashboard,
        name="portal_dashboard"
    ),
''',
    "افزودن مسیر تغییر رمز دانش‌آموز",
)

# 5) Coach-facing student detail: show reset form for existing account.
detail_path = "students/templates/students/student_detail.html"
files[detail_path] = replace_once(
    files[detail_path],
    '''                <p class="portal-account-caption">
                    🔒 رمز عبور به‌صورت هش‌شده ذخیره می‌شود و امکان مشاهده رمز فعلی وجود ندارد.
                    برای تغییر آن باید از قابلیت بازنشانی رمز استفاده شود.
                </p>
''',
    '''                <p class="portal-account-caption">
                    🔒 رمز فعلی قابل مشاهده نیست و به‌صورت امن ذخیره می‌شود.
                    {% if student.must_change_password %}
                        دانش‌آموز پس از ورود باید رمز شخصی خود را تعیین کند.
                    {% else %}
                        دانش‌آموز می‌تواند از پنل خودش رمز را تغییر دهد.
                    {% endif %}
                </p>

                <form
                    method="post"
                    action="{% url 'students:portal_account_reset_password' student.id %}"
                    class="portal-account-form"
                >
                    {% csrf_token %}
                    <div class="portal-account-fields">
                        <div class="portal-field">
                            <label for="reset-portal-password1">رمز موقت جدید</label>
                            <input
                                id="reset-portal-password1"
                                type="password"
                                name="password1"
                                required
                                autocomplete="new-password"
                                placeholder="رمز موقت قوی وارد کنید"
                            >
                            <span class="portal-field-hint">این رمز فقط برای ورود موقت است.</span>
                        </div>
                        <div class="portal-field">
                            <label for="reset-portal-password2">تکرار رمز موقت</label>
                            <input
                                id="reset-portal-password2"
                                type="password"
                                name="password2"
                                required
                                autocomplete="new-password"
                                placeholder="رمز موقت را دوباره وارد کنید"
                            >
                            <span class="portal-field-hint">رمز باید با قوانین امنیتی سامانه سازگار باشد.</span>
                        </div>
                    </div>
                    <div class="portal-form-footer">
                        <div class="portal-security-hint">
                            <span aria-hidden="true">🛡️</span>
                            <span>پس از بازنشانی، ورودهای قبلی نامعتبر می‌شوند و دانش‌آموز در ورود بعدی باید رمز شخصی تعیین کند.</span>
                        </div>
                        <button type="submit" class="portal-submit-button">
                            بازنشانی و تعیین رمز موقت
                        </button>
                    </div>
                </form>
''',
    "افزودن فرم بازنشانی رمز به جزئیات دانش‌آموز",
)
files[detail_path] = replace_once(
    files[detail_path],
    '''                            <span class="portal-field-hint">رمز عبور مطابق قوانین امنیتی سامانه بررسی می‌شود.</span>
''',
    '''                            <span class="portal-field-hint">این رمز موقت است؛ دانش‌آموز پس از اولین ورود باید رمز شخصی جدید انتخاب کند.</span>
''',
    "توضیح رمز موقت در فرم ساخت حساب",
)
files[detail_path] = replace_once(
    files[detail_path],
    '''                            ساخت حساب دانش‌آموز
''',
    '''                            ساخت حساب و تعیین رمز موقت
''',
    "تغییر عنوان دکمه ساخت حساب",
)

# 6) Student dashboard: a link for voluntary password changes.
dashboard_path = "students/templates/students/portal/dashboard.html"
files[dashboard_path] = replace_once(
    files[dashboard_path],
    '''</style>


<div class="portal-dashboard">
''',
    '''.portal-password-link {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 38px;
    margin-top: 16px;
    padding: 0 14px;
    border: 1px solid var(--border);
    border-radius: 10px;
    color: var(--text-soft);
    background: rgba(78,140,255,.07);
    text-decoration: none;
    font-size: 11px;
    font-weight: 800;
}

.portal-password-link:hover {
    border-color: var(--blue);
    color: var(--text);
}

</style>


<div class="portal-dashboard">
''',
    "افزودن استایل لینک تغییر رمز",
)
files[dashboard_path] = replace_once(
    files[dashboard_path],
    '''            </div>

        </section>


        <!-- ==============================
             ATTENDANCE SUMMARY
''',
    '''            </div>

            <a class="portal-password-link" href="{% url 'students:portal_change_password' %}">
                🔐 تغییر رمز عبور
            </a>

        </section>


        <!-- ==============================
             ATTENDANCE SUMMARY
''',
    "افزودن لینک تغییر رمز در پنل دانش‌آموز",
)

change_template = '''{% extends "base.html" %}

{% block title %}تغییر رمز عبور — پنل دانش‌آموز{% endblock %}

{% block content %}
<style>
.portal-password-page {
    min-height: 70vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 35px 15px;
}
.portal-password-card {
    width: 100%;
    max-width: 520px;
    padding: 28px;
    border: 1px solid var(--border);
    border-radius: 20px;
    background: var(--card);
    box-shadow: var(--shadow);
}
.portal-password-card h1 {
    margin: 0 0 10px;
    color: var(--text);
    font-size: 20px;
    font-weight: 900;
}
.portal-password-description {
    margin: 0 0 22px;
    color: var(--text-muted);
    font-size: 12px;
    line-height: 2;
}
.portal-password-notice {
    margin-bottom: 20px;
    padding: 13px 15px;
    border: 1px solid rgba(232, 190, 90, .28);
    border-radius: 12px;
    background: rgba(232, 190, 90, .08);
    color: var(--text-soft);
    font-size: 11px;
    line-height: 2;
}
.portal-password-field {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 17px;
}
.portal-password-field label {
    color: var(--text-soft);
    font-size: 11px;
    font-weight: 800;
}
.portal-password-field input {
    width: 100%;
    box-sizing: border-box;
    min-height: 48px;
    padding: 12px 13px;
    border: 1px solid var(--border);
    border-radius: 11px;
    outline: none;
    background: rgba(255,255,255,.035);
    color: var(--text);
    font-family: inherit;
    font-size: 12px;
    direction: ltr;
    text-align: left;
}
.portal-password-field input:focus {
    border-color: var(--blue);
}
.portal-password-error {
    color: #ff8293;
    font-size: 10px;
    line-height: 1.8;
}
.portal-password-button {
    width: 100%;
    min-height: 48px;
    margin-top: 5px;
    border: 0;
    border-radius: 11px;
    background: linear-gradient(120deg, var(--blue), var(--purple));
    color: white;
    font-family: inherit;
    font-size: 12px;
    font-weight: 900;
    cursor: pointer;
}
.portal-password-button:hover {
    filter: brightness(1.08);
}
@media (max-width: 520px) {
    .portal-password-card { padding: 21px 16px; }
}
</style>

<div class="portal-password-page">
    <section class="portal-password-card" dir="rtl">
        <h1>🔐 تغییر رمز عبور</h1>
        <p class="portal-password-description">
            برای امنیت حساب کاربری، رمز فعلی را وارد کن و یک رمز شخصی جدید انتخاب کن.
        </p>

        {% if student.must_change_password %}
            <div class="portal-password-notice" role="status">
                رمز فعلی که مربی در اختیارت گذاشته موقت است. برای ورود به پنل، باید همین حالا رمز شخصی خودت را تعیین کنی.
            </div>
        {% endif %}

        <form method="post" novalidate>
            {% csrf_token %}

            {% for field in form %}
                <div class="portal-password-field">
                    <label for="{{ field.id_for_label }}">{{ field.label }}</label>
                    {{ field }}
                    {% for error in field.errors %}
                        <span class="portal-password-error">{{ error }}</span>
                    {% endfor %}
                </div>
            {% endfor %}

            {% for error in form.non_field_errors %}
                <div class="portal-password-error">{{ error }}</div>
            {% endfor %}

            <button type="submit" class="portal-password-button">
                ذخیره رمز جدید و ورود به پنل
            </button>
        </form>
    </section>
</div>
{% endblock %}
'''

migration = '''from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("students", "0007_student_portal_user"),
    ]

    operations = [
        migrations.AddField(
            model_name="student",
            name="must_change_password",
            field=models.BooleanField(
                default=False,
                verbose_name="الزام به تغییر رمز عبور",
            ),
        ),
    ]
'''

# All replacements have been validated. Back up files before writing.
backup_dir = ROOT.parent / (ROOT.name + "_backup_student_password_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
backup_dir.mkdir(parents=True, exist_ok=False)
for relative in files:
    backup_path = backup_dir / relative
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / relative, backup_path)

for relative, content in files.items():
    (ROOT / relative).write_text(content, encoding="utf-8")

for relative, content in {
    "students/migrations/0008_student_must_change_password.py": migration,
    "students/templates/students/portal/change_password.html": change_template,
}.items():
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

print("تغییرات مدیریت رمز دانش‌آموز با موفقیت اعمال شد.")
print("فایل‌های اصلاح‌شده:", len(files))
print("فایل‌های جدید:", len(new_files))
print("نسخه پشتیبان فایل‌های قبلی:", backup_dir.name)
print("گام بعد: python manage.py makemigrations --check سپس python manage.py migrate")
