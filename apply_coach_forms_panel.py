#!/usr/bin/env python
# Installer for the Rooyesh mobile-first coach forms panel.
# Run from the project root: python apply_coach_forms_panel.py
from pathlib import Path
import shutil
import base64
import io
import tempfile
import zipfile

BASE_DIR = Path(__file__).resolve().parent
SOURCE_ARCHIVE_B64 = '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YWNoX2Zvcm1zL3RlbXBsYXRlcy9jb2FjaF9mb3Jtcy9kYXNoYm9hcmQuaHRtbFBLAQIUAxQAAAAIALaCil0RgDYlHwwAAN8oAAAzAAAAAAAAAAAAAACAATgeAABjb2FjaF9mb3Jtcy90ZW1wbGF0ZXMvY29hY2hfZm9ybXMvZm9ybV9idWlsZGVyLmh0bWxQSwECFAMUAAAACAC2gopdylbmoeADAADqCgAAKwAAAAAAAAAAAAAAgAGoKgAAY29hY2hfZm9ybXMvdGVtcGxhdGVzL2NvYWNoX2Zvcm1zL2Jhc2UuaHRtbFBLAQIUAxQAAAAIALaCil3Jzr+amwIAADQEAAA3AAAAAAAAAAAAAACAAdEuAABjb2FjaF9mb3Jtcy90ZW1wbGF0ZXMvY29hY2hfZm9ybXMvZm9ybV91bmF2YWlsYWJsZS5odG1sUEsBAhQDFAAAAAgAtoKKXU8zKW4TBQAA4wwAADQAAAAAAAAAAAAAAIABwTEAAGNvYWNoX2Zvcm1zL3RlbXBsYXRlcy9jb2FjaF9mb3Jtcy9yZWdpc3RyYXRpb25zLmh0bWxQSwECFAMUAAAACAC2gopdOz3pemIDAABVBgAANwAAAAAAAAAAAAAAgAEmNwAAY29hY2hfZm9ybXMvdGVtcGxhdGVzL2NvYWNoX2Zvcm1zL3JlZ2lzdHJhdGlvbl9wZGYuaHRtbFBLAQIUAxQAAAAIALaCil2jINTvXg4AAGUzAAAsAAAAAAAAAAAAAACAAd06AABjb2FjaF9mb3Jtcy9zdGF0aWMvY29hY2hfZm9ybXMvY3NzL3BhbmVsLmNzc1BLAQIUAxQAAAAIALaCil3IHCw3SgEAAB0DAABAAAAAAAAAAAAAAACAAYVJAABkamFuZ29fZm9ybXNfd29ya2Zsb3dzL21pZ3JhdGlvbnMvMDEwMF9hZGRfY29hY2hfcGFuZWxfZmllbGRzLnB5UEsFBgAAAAAPAA8ABwUAAC1LAAAAAA=='
TARGET_APP = BASE_DIR / "coach_forms"
TARGET_MIGRATION = BASE_DIR / "django_forms_workflows" / "migrations" / "0100_add_coach_panel_fields.py"

PATCHES = [
    (
        "config/settings.py",
        '    "finance",',
        '    "finance",\n    "coach_forms.apps.CoachFormsConfig",',
        1,
    ),
    (
        "config/urls.py",
        '    path("finance/", include("finance.urls")),',
        '    path("finance/", include("finance.urls")),\n    path("coach/forms/", include("coach_forms.urls")),',
        1,
    ),
    (
        "coaches/templates/coaches/dashboard.html",
        "                <!-- My Students -->",
        '                <!-- Coach Forms Panel -->\n\n                <a\n                    href="{% url \'coach_forms:dashboard\' %}"\n                    class="menu-item"\n                >\n\n                    <span class="menu-icon">\n                        🧩\n                    </span>\n\n                    <span>\n                        فرم\u200cساز و ثبت\u200cنام\u200cها\n                    </span>\n\n                </a>\n\n\n                <!-- My Students -->',
        (1, 2),
    ),
    (
        "django_forms_workflows/models.py",
        '    close_date = models.DateTimeField(\n        null=True,\n        blank=True,\n        help_text="Automatically stop accepting submissions after this date/time",\n    )',
        '    close_date = models.DateTimeField(\n        null=True,\n        blank=True,\n        help_text="Automatically stop accepting submissions after this date/time",\n    )\n    open_date = models.DateField(\n        null=True,\n        blank=True,\n        help_text="Date from which submissions are accepted (local site date).",\n    )\n    is_coach_managed = models.BooleanField(\n        default=False,\n        help_text="Form is managed through the Rooyesh coach forms panel.",\n    )',
        1,
    ),
    (
        "django_forms_workflows/models.py",
        '        ("date", "Date"),',
        '        ("date", "Date"),\n        ("jalali_date", "Jalali Date"),',
        1,
    ),
    (
        "django_forms_workflows/forms.py",
        'from django.utils.safestring import mark_safe',
        'from django.utils.safestring import mark_safe\nfrom home.utils.jalali import format_jalali_date, parse_jalali_date',
        1,
    ),
    (
        "django_forms_workflows/forms.py",
        '# ---------------------------------------------------------------------------\n# Display-text widget (read-only markdown/plain-text block)',
        '''class JalaliDateField(forms.DateField):
    # Accept Jalali input while storing a normal Gregorian date.
    default_error_messages = {
        "invalid": "تاریخ را به شکل ۱۴۰۵/۰۹/۱۲ وارد کنید.",
    }

    def to_python(self, value):
        if value in self.empty_values:
            return None
        try:
            return parse_jalali_date(value)
        except ValidationError:
            raise ValidationError(self.error_messages["invalid"], code="invalid")

    def prepare_value(self, value):
        if isinstance(value, str):
            try:
                value = parse_jalali_date(value)
            except ValidationError:
                return value
        if isinstance(value, date):
            return format_jalali_date(value)
        return value


# ---------------------------------------------------------------------------
# Display-text widget (read-only markdown/plain-text block)''',
        1,
    ),
    (
        "django_forms_workflows/forms.py",
        '        elif field_def.field_type == "date":\n            widget_attrs["type"] = "date"\n            self.fields[field_def.field_name] = forms.DateField(\n                widget=forms.DateInput(attrs=widget_attrs), **field_args\n            )',
        '''        elif field_def.field_type == "jalali_date":
            widget_attrs["placeholder"] = "۱۴۰۵/۰۹/۱۲"
            widget_attrs["inputmode"] = "numeric"
            widget_attrs["dir"] = "ltr"
            widget_attrs["class"] = (widget_attrs.get("class", "") + " jalali-date-input").strip()
            self.fields[field_def.field_name] = JalaliDateField(
                widget=forms.TextInput(attrs=widget_attrs), **field_args
            )

        elif field_def.field_type == "date":
            widget_attrs["type"] = "date"
            self.fields[field_def.field_name] = forms.DateField(
                widget=forms.DateInput(attrs=widget_attrs), **field_args
            )''',
        2,
    ),
    (
        "django_forms_workflows/api_views.py",
        '    "date": {"type": "string", "format": "date"},',
        '    "date": {"type": "string", "format": "date"},\n    "jalali_date": {"type": "string", "format": "date", "description": "Jalali date input; stored as ISO Gregorian date."},',
        1,
    ),
    (
        "requirements.txt",
        "jdatetime==6.1.1",
        "jdatetime==6.1.1\nweasyprint>=65.0",
        1,
    ),
]

VIEWS_MARKER = '    if form_def.close_date and timezone.now() >= form_def.close_date:'
VIEWS_GUARD = (
    "    if form_def.open_date and timezone.localdate() < form_def.open_date:\n"
    "        return render(\n"
    "            request,\n"
    '            "coach_forms/form_unavailable.html",\n'
    '            {"form_def": form_def},\n'
    "            status=403,\n"
    "        )\n\n"
)


def apply_patch(relative_path, old, new, expected):
    path = BASE_DIR / relative_path
    if not path.exists():
        raise RuntimeError(f"فایل پیدا نشد: {relative_path}")
    content = path.read_text(encoding="utf-8-sig")
    if new in content:
        return False
    count = content.count(old)
    valid_counts = expected if isinstance(expected, tuple) else (expected,)
    if count not in valid_counts:
        expected_text = " یا ".join(str(value) for value in valid_counts)
        raise RuntimeError(
            f"ساختار {relative_path} با نسخه مورد انتظار منطبق نیست "
            f"(تعداد نشانگر: {count}، انتظار: {expected_text})."
        )
    backup = path.with_suffix(path.suffix + ".coach_forms.bak")
    if not backup.exists():
        shutil.copy2(path, backup)
    path.write_text(content.replace(old, new), encoding="utf-8")
    return True


def main():
    if not (BASE_DIR / "manage.py").exists():
        raise SystemExit("این اسکریپت باید در ریشه پروژه رویش، کنار manage.py اجرا شود.")
    if TARGET_APP.exists():
        raise SystemExit("پوشه coach_forms از قبل وجود دارد؛ برای جلوگیری از بازنویسی متوقف شدم.")
    if TARGET_MIGRATION.exists():
        raise SystemExit(f"فایل مهاجرت از قبل وجود دارد: {TARGET_MIGRATION}")

    copied_migration = False
    copied_app = False
    try:
        payload = base64.b64decode(SOURCE_ARCHIVE_B64)
        with tempfile.TemporaryDirectory(prefix="rooyesh_coach_forms_") as temp_dir:
            with zipfile.ZipFile(io.BytesIO(payload)) as source_zip:
                source_zip.extractall(temp_dir)
            source_root = Path(temp_dir)
            source_app = source_root / "coach_forms"
            migration_source = source_root / "django_forms_workflows" / "migrations" / TARGET_MIGRATION.name
            if not source_app.is_dir() or not migration_source.is_file():
                raise RuntimeError("محتوای داخلی نصب‌کننده ناقص است.")
            shutil.copytree(source_app, TARGET_APP)
            copied_app = True
            shutil.copy2(migration_source, TARGET_MIGRATION)
            copied_migration = True

        for relative_path, old, new, expected in PATCHES:
            apply_patch(relative_path, old, new, expected)

        views_path = BASE_DIR / "django_forms_workflows" / "views.py"
        views_content = views_path.read_text(encoding="utf-8-sig")
        if "form_def.open_date and timezone.localdate() < form_def.open_date" not in views_content:
            if views_content.count(VIEWS_MARKER) != 2:
                raise RuntimeError("نشانگر کنترل تاریخ پایان در views.py با ساختار فعلی هماهنگ نیست.")
            backup = views_path.with_suffix(views_path.suffix + ".coach_forms.bak")
            if not backup.exists():
                shutil.copy2(views_path, backup)
            views_path.write_text(views_content.replace(VIEWS_MARKER, VIEWS_GUARD + VIEWS_MARKER), encoding="utf-8")

        print("✅ فایل‌های پنل کپی و تغییرات موردنیاز اعمال شدند.")
        print("مرحله بعد را به همین ترتیب اجرا کن:")
        print("  pip install -r requirements.txt")
        print("  python manage.py migrate")
        print("  python manage.py check")
        print("پنل مربیان: /coach/forms/")
        print("ورود: همان حساب مربی در /coaches/login/")
    except Exception:
        if copied_app:
            shutil.rmtree(TARGET_APP, ignore_errors=True)
        if copied_migration and TARGET_MIGRATION.exists():
            TARGET_MIGRATION.unlink()
        for relative_path, *_ in PATCHES:
            path = BASE_DIR / relative_path
            backup = path.with_suffix(path.suffix + ".coach_forms.bak")
            if backup.exists():
                shutil.copy2(backup, path)
        views_path = BASE_DIR / "django_forms_workflows" / "views.py"
        views_backup = views_path.with_suffix(views_path.suffix + ".coach_forms.bak")
        if views_backup.exists():
            shutil.copy2(views_backup, views_path)
        print("❌ نصب کامل نشد؛ نسخه‌های پشتیبان حفظ شده‌اند.")
        raise


if __name__ == "__main__":
    main()
