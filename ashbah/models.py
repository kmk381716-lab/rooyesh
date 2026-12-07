from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone


class AshbahManager(models.Model):
    username = models.CharField(max_length=150, unique=True, verbose_name="نام کاربری")
    password = models.CharField(max_length=128, verbose_name="رمز هش‌شده")
    display_name = models.CharField(max_length=120, default="مدیر اشباح", verbose_name="نام نمایشی")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "مدیر اشباح"
        verbose_name_plural = "مدیران اشباح"

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def __str__(self):
        return self.display_name


class AshbahMember(models.Model):
    username = models.CharField(max_length=150, unique=True, verbose_name="نام کاربری")
    password = models.CharField(max_length=128, verbose_name="رمز هش‌شده")
    full_name = models.CharField(max_length=160, verbose_name="نام و نام خانوادگی")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    must_change_password = models.BooleanField(default=True, verbose_name="تغییر رمز در ورود اول")
    created_at = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "عضو اشباح"
        verbose_name_plural = "اعضای اشباح"
        ordering = ["full_name"]

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def __str__(self):
        return self.full_name


class Task(models.Model):
    CHECKLIST = "checklist"
    WRITTEN = "written"
    TASK_TYPES = [(CHECKLIST, "تسک تیک‌دار"), (WRITTEN, "تسک متنی")]

    member = models.ForeignKey(AshbahMember, on_delete=models.CASCADE, related_name="tasks", verbose_name="عضو")
    created_by = models.ForeignKey(AshbahManager, on_delete=models.PROTECT, related_name="created_tasks")
    title = models.CharField(max_length=180, verbose_name="عنوان تسک")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    task_type = models.CharField(max_length=20, choices=TASK_TYPES, verbose_name="نوع تسک")
    due_date = models.DateField(null=True, blank=True, verbose_name="مهلت انجام")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "تسک اشباح"
        verbose_name_plural = "تسک‌های اشباح"
        ordering = ["due_date", "-created_at"]

    def __str__(self):
        return self.title


class TaskItem(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="items")
    title = models.CharField(max_length=220, verbose_name="مورد چک‌لیست")
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.title


class TaskSubmission(models.Model):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REVISION = "revision"
    STATUSES = [
        (PENDING, "شروع نشده"),
        (IN_PROGRESS, "در حال انجام"),
        (SUBMITTED, "ارسال شده"),
        (APPROVED, "تأیید شده"),
        (REVISION, "نیازمند اصلاح"),
    ]

    task = models.OneToOneField(Task, on_delete=models.CASCADE, related_name="submission")
    status = models.CharField(max_length=20, choices=STATUSES, default=PENDING)
    written_answer = models.TextField(blank=True, verbose_name="پاسخ متنی")
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True, verbose_name="یادداشت مدیر")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "پاسخ تسک"
        verbose_name_plural = "پاسخ‌های تسک"
        ordering = ["-updated_at"]


class TaskItemCompletion(models.Model):
    submission = models.ForeignKey(TaskSubmission, on_delete=models.CASCADE, related_name="completed_items")
    item = models.ForeignKey(TaskItem, on_delete=models.CASCADE, related_name="completions")
    is_completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["submission", "item"], name="unique_ashbah_item_completion")]
