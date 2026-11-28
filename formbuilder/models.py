
import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


# ============================================================
# 1. DYNAMIC FORM
# اطلاعات اصلی هر فرم
# ============================================================

class DynamicForm(models.Model):

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشر شده"
        DISABLED = "disabled", "غیرفعال"

    title = models.CharField(
        max_length=200,
        verbose_name="عنوان فرم"
    )

    description = models.TextField(
        blank=True,
        verbose_name="توضیحات فرم"
    )

    slug = models.SlugField(
        max_length=180,
        unique=True,
        allow_unicode=True,
        blank=True,
        editable=False,
        verbose_name="شناسه لینک"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
        verbose_name="وضعیت فرم"
    )

    # محدودیت تعداد پاسخ‌ها
    # مقدار None یعنی بدون محدودیت
    max_submissions = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="حداکثر تعداد ثبت پاسخ"
    )

    # تاریخ شروع و پایان انتشار
    # ورودی و نمایش این تاریخ‌ها در رابط کاربری شمسی خواهد بود.
    start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="تاریخ شروع فرم"
    )

    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="تاریخ پایان فرم"
    )

    success_message = models.TextField(
        blank=True,
        default="پاسخ شما با موفقیت ثبت شد.",
        verbose_name="پیام پس از ثبت پاسخ"
    )

    # سازنده فرم
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_dynamic_forms",
        verbose_name="ایجادکننده"
    )

    published_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان اولین انتشار"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش"
    )

    class Meta:
        verbose_name = "فرم"
        verbose_name_plural = "فرم‌ها"
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["status", "created_at"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):

        # ساخت لینک اختصاصی در زمان ایجاد فرم
        if not self.slug:

            base_slug = slugify(
                self.title,
                allow_unicode=True
            )[:150].strip("-")

            if not base_slug:
                base_slug = "form"

            candidate = base_slug

            if DynamicForm.objects.filter(
                slug=candidate
            ).exclude(pk=self.pk).exists():

                candidate = (
                    f"{base_slug}-{uuid.uuid4().hex[:8]}"
                )

            self.slug = candidate

        # ذخیره زمان اولین انتشار
        if (
            self.status == self.Status.PUBLISHED
            and self.published_at is None
        ):
            self.published_at = timezone.now()

        super().save(*args, **kwargs)

    def clean(self):

        super().clean()

        if (
            self.start_date
            and self.end_date
            and self.end_date < self.start_date
        ):
            raise ValidationError({
                "end_date": "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."
            })

    @property
    def submission_count(self):
        return self.submissions.count()

    @property
    def remaining_submissions(self):

        if self.max_submissions is None:
            return None

        remaining = (
            self.max_submissions - self.submission_count
        )

        return max(remaining, 0)

    def can_accept_submissions(self, on_date=None):

        if self.status != self.Status.PUBLISHED:
            return False

        today = on_date or timezone.localdate()

        if self.start_date and today < self.start_date:
            return False

        if self.end_date and today > self.end_date:
            return False

        if self.max_submissions is not None:
            if self.submission_count >= self.max_submissions:
                return False

        return True


# ============================================================
# 2. FORM FIELD
# فیلدهای پویا و قابل تنظیم فرم
# ============================================================

class FormField(models.Model):

    class FieldType(models.TextChoices):

        SHORT_TEXT = "short_text", "متن کوتاه"

        LONG_TEXT = "long_text", "متن بلند"

        NUMBER = "number", "عدد"

        DATE = "date", "تاریخ"

        TIME = "time", "ساعت"

        EMAIL = "email", "ایمیل"

        PHONE = "phone", "شماره تلفن"

        SELECT = "select", "منوی انتخابی"

        MULTI_SELECT = "multi_select", "انتخاب چندگانه"

        RADIO = "radio", "دکمه‌های رادیویی"

        HEADING = "heading", "عنوان"

        DESCRIPTION = "description", "توضیحات"

        DIVIDER = "divider", "جداکننده"

    class ChoiceTypes(models.TextChoices):

        SELECT = "select", "منوی انتخابی"

        MULTI_SELECT = "multi_select", "انتخاب چندگانه"

        RADIO = "radio", "دکمه‌های رادیویی"

    form = models.ForeignKey(
        DynamicForm,
        on_delete=models.CASCADE,
        related_name="fields",
        verbose_name="فرم"
    )

    # نوع فیلد
    field_type = models.CharField(
        max_length=20,
        choices=FieldType.choices,
        verbose_name="نوع فیلد"
    )

    # عنوان نمایشی فیلد
    label = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="عنوان فیلد"
    )

    # شناسه داخلی فیلد
    # در پاسخ‌ها برای تشخیص فیلد استفاده می‌شود.
    key = models.CharField(
        max_length=80,
        blank=True,
        editable=False,
        verbose_name="شناسه فیلد"
    )

    # محتوای مخصوص عنوان و توضیحات
    content = models.TextField(
        blank=True,
        verbose_name="محتوای نمایشی"
    )

    placeholder = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="متن راهنما داخل فیلد"
    )

    help_text = models.TextField(
        blank=True,
        verbose_name="راهنمای فیلد"
    )

    default_value = models.TextField(
        blank=True,
        verbose_name="مقدار پیش‌فرض"
    )

    required = models.BooleanField(
        default=False,
        verbose_name="پاسخ اجباری"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال"
    )

    # ترتیب نمایش فیلدها
    position = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب نمایش"
    )

    # -----------------------------------------
    # اعتبارسنجی متنی
    # -----------------------------------------

    min_length = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="حداقل تعداد کاراکتر"
    )

    max_length = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="حداکثر تعداد کاراکتر"
    )

    # -----------------------------------------
    # اعتبارسنجی عددی
    # -----------------------------------------

    min_number = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name="حداقل مقدار عددی"
    )

    max_number = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name="حداکثر مقدار عددی"
    )

    # -----------------------------------------
    # اعتبارسنجی تاریخ
    # -----------------------------------------
    # مقادیر در دیتابیس میلادی ذخیره می‌شوند.
    # رابط کاربری این تاریخ‌ها را شمسی دریافت و نمایش می‌دهد.

    min_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="حداقل تاریخ مجاز"
    )

    max_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="حداکثر تاریخ مجاز"
    )

    # -----------------------------------------
    # اعتبارسنجی ساعت
    # -----------------------------------------

    min_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="حداقل ساعت مجاز"
    )

    max_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="حداکثر ساعت مجاز"
    )

    # -----------------------------------------
    # اعتبارسنجی الگو
    # -----------------------------------------

    regex_pattern = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="الگوی اعتبارسنجی"
    )

    validation_message = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="پیام خطای اعتبارسنجی"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش"
    )

    class Meta:

        verbose_name = "فیلد فرم"
        verbose_name_plural = "فیلدهای فرم"

        ordering = ["position", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["form", "key"],
                name="unique_dynamic_form_field_key"
            )
        ]

        indexes = [
            models.Index(fields=["form", "position"]),
            models.Index(fields=["form", "is_active"]),
        ]

    def __str__(self):
        return self.label or self.get_field_type_display()

    @property
    def is_layout_field(self):

        return self.field_type in [
            self.FieldType.HEADING,
            self.FieldType.DESCRIPTION,
            self.FieldType.DIVIDER,
        ]

    @property
    def has_options(self):

        return self.field_type in [
            self.FieldType.SELECT,
            self.FieldType.MULTI_SELECT,
            self.FieldType.RADIO,
        ]

    def save(self, *args, **kwargs):

        # شناسه داخلی مستقل از عنوان فیلد
        if not self.key:
            self.key = f"field_{uuid.uuid4().hex[:16]}"

        super().save(*args, **kwargs)

    def clean(self):

        super().clean()

        errors = {}

        # فیلدهای نمایشی نباید اجباری باشند.
        if self.is_layout_field and self.required:
            errors["required"] = (
                "فیلدهای عنوان، توضیحات و جداکننده پاسخ دریافت نمی‌کنند."
            )

        # فیلدهای ورودی باید عنوان داشته باشند.
        if not self.is_layout_field and not self.label.strip():
            errors["label"] = "عنوان فیلد الزامی است."

        # عنوان و توضیحات باید محتوا داشته باشند.
        if self.field_type in [
            self.FieldType.HEADING,
            self.FieldType.DESCRIPTION,
        ] and not self.content.strip():

            errors["content"] = "محتوای این بخش الزامی است."

        # کنترل طول متن
        if (
            self.min_length is not None
            and self.max_length is not None
            and self.min_length > self.max_length
        ):
            errors["max_length"] = (
                "حداکثر طول نمی‌تواند کمتر از حداقل طول باشد."
            )

        # کنترل محدودیت عددی
        if (
            self.min_number is not None
            and self.max_number is not None
            and self.min_number > self.max_number
        ):
            errors["max_number"] = (
                "حداکثر مقدار نمی‌تواند کمتر از حداقل مقدار باشد."
            )

        # کنترل محدودیت تاریخ
        if (
            self.min_date is not None
            and self.max_date is not None
            and self.min_date > self.max_date
        ):
            errors["max_date"] = (
                "حداکثر تاریخ نمی‌تواند قبل از حداقل تاریخ باشد."
            )

        # کنترل محدودیت ساعت
        if (
            self.min_time is not None
            and self.max_time is not None
            and self.min_time > self.max_time
        ):
            errors["max_time"] = (
                "حداکثر ساعت نمی‌تواند قبل از حداقل ساعت باشد."
            )

        # بررسی صحیح بودن عبارت Regex
        if self.regex_pattern:

            try:
                re.compile(self.regex_pattern)

            except re.error:
                errors["regex_pattern"] = (
                    "الگوی اعتبارسنجی واردشده معتبر نیست."
                )

        if errors:
            raise ValidationError(errors)


# ============================================================
# 3. FORM OPTION
# گزینه‌های فیلدهای انتخابی
# ============================================================

class FormOption(models.Model):

    field = models.ForeignKey(
        FormField,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name="فیلد"
    )

    label = models.CharField(
        max_length=200,
        verbose_name="عنوان گزینه"
    )

    value = models.CharField(
        max_length=255,
        verbose_name="مقدار گزینه"
    )

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب نمایش"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال"
    )

    class Meta:

        verbose_name = "گزینه فرم"
        verbose_name_plural = "گزینه‌های فرم"

        ordering = ["position", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["field", "value"],
                name="unique_form_field_option_value"
            )
        ]

        indexes = [
            models.Index(fields=["field", "position"]),
        ]

    def __str__(self):
        return self.label

    def clean(self):

        super().clean()

        if self.field_id and not self.field.has_options:
            raise ValidationError(
                "فقط فیلدهای انتخابی می‌توانند گزینه داشته باشند."
            )


# ============================================================
# 4. FORM SUBMISSION
# هر بار ثبت پاسخ توسط یک کاربر
# ============================================================

class FormSubmission(models.Model):

    form = models.ForeignKey(
        DynamicForm,
        on_delete=models.PROTECT,
        related_name="submissions",
        verbose_name="فرم"
    )

    # کد اختصاصی هر پاسخ
    reference_code = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name="کد پیگیری"
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="زمان ثبت پاسخ"
    )

    class Meta:

        verbose_name = "پاسخ ثبت‌شده"
        verbose_name_plural = "پاسخ‌های ثبت‌شده"

        ordering = ["-submitted_at"]

        indexes = [
            models.Index(fields=["form", "submitted_at"]),
        ]

    def __str__(self):

        return (
            f"{self.form.title} - "
            f"{self.reference_code}"
        )

    @property
    def answer_count(self):
        return self.answers.count()


# ============================================================
# 5. FORM ANSWER
# پاسخ هر فیلد
# ============================================================

class FormAnswer(models.Model):

    submission = models.ForeignKey(
        FormSubmission,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="پاسخ ثبت‌شده"
    )

    # ممکن است فیلد بعداً حذف شود.
    # اطلاعات اصلی آن را در فیلدهای snapshot حفظ می‌کنیم.
    field = models.ForeignKey(
        FormField,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="answers",
        verbose_name="فیلد اصلی"
    )

    # -----------------------------------------
    # اطلاعات ثابت فیلد در زمان ثبت پاسخ
    # -----------------------------------------

    field_key_snapshot = models.CharField(
        max_length=80,
        verbose_name="شناسه فیلد در زمان ثبت"
    )

    field_label_snapshot = models.CharField(
        max_length=200,
        verbose_name="عنوان فیلد در زمان ثبت"
    )

    field_type_snapshot = models.CharField(
        max_length=20,
        choices=FormField.FieldType.choices,
        verbose_name="نوع فیلد در زمان ثبت"
    )

    field_order_snapshot = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب فیلد در زمان ثبت"
    )

    # -----------------------------------------
    # مقادیر پاسخ
    # -----------------------------------------

    text_value = models.TextField(
        blank=True,
        verbose_name="پاسخ متنی"
    )

    number_value = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name="پاسخ عددی"
    )

    date_value = models.DateField(
        null=True,
        blank=True,
        verbose_name="پاسخ تاریخ"
    )

    time_value = models.TimeField(
        null=True,
        blank=True,
        verbose_name="پاسخ ساعت"
    )

    # برای پاسخ‌های چندانتخابی
    # نمونه: ["football", "swimming"]
    json_value = models.JSONField(
        null=True,
        blank=True,
        verbose_name="پاسخ ساختاریافته"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ذخیره پاسخ"
    )

    class Meta:

        verbose_name = "پاسخ فیلد"
        verbose_name_plural = "پاسخ فیلدها"

        ordering = [
            "field_order_snapshot",
            "id"
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["submission", "field"],
                name="unique_answer_per_submission_field"
            )
        ]

        indexes = [
            models.Index(fields=["submission", "field_order_snapshot"]),
        ]

    def __str__(self):

        return (
            f"{self.field_label_snapshot}: "
            f"{self.get_value()}"
        )

    def save(self, *args, **kwargs):

        # حفظ اطلاعات فیلد هنگام ثبت پاسخ
        if self.field_id:

            self.field_key_snapshot = self.field.key

            self.field_label_snapshot = self.field.label

            self.field_type_snapshot = self.field.field_type

            self.field_order_snapshot = self.field.position

        super().save(*args, **kwargs)

    def clean(self):

        super().clean()

        if (
            self.field_id
            and self.submission_id
            and self.field.form_id != self.submission.form_id
        ):
            raise ValidationError(
                "این فیلد متعلق به فرم انتخاب‌شده نیست."
            )

    def get_value(self):

        if self.json_value is not None:
            return self.json_value

        if self.number_value is not None:
            return self.number_value

        if self.date_value is not None:
            return self.date_value

        if self.time_value is not None:
            return self.time_value

        return self.text_value
