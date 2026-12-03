from django.contrib.auth.models import User
from django.db import models


class StudentGroup(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="نام گروه"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    class Meta:
        verbose_name = "گروه دانش‌آموزان"
        verbose_name_plural = "گروه‌های دانش‌آموزان"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Student(models.Model):

    coach = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="students",
        verbose_name="مربی"
    )

    portal_user = models.OneToOneField(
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

    first_name = models.CharField(
        max_length=100,
        verbose_name="نام"
    )

    last_name = models.CharField(
        max_length=100,
        verbose_name="نام خانوادگی"
    )

    group = models.ForeignKey(
        StudentGroup,
        on_delete=models.PROTECT,
        related_name="students",
        blank=True,
        null=True,
        verbose_name="گروه"
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="شماره تماس دانش‌آموز"
    )

    parent_phone_1 = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="شماره تماس والد اول"
    )

    parent_phone_2 = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="شماره تماس والد دوم"
    )

    status_note = models.TextField(
        blank=True,
        default="",
        verbose_name="وضعیت و توضیحات دانش‌آموز"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    class Meta:
        verbose_name = "دانش‌آموز"
        verbose_name_plural = "دانش‌آموزان"
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Attendance(models.Model):

    ATTENDANCE_TYPES = [
        ("heyat", "هیئت"),
        ("weekly_class", "کلاس هفتگی"),
        ("ordo", "اردو"),
    ]

    STATUS_CHOICES = [
        ("present", "حاضر"),
        ("absent", "غایب"),
        ("excused", "موجه"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="attendances",
        verbose_name="دانش‌آموز"
    )

    attendance_type = models.CharField(
        max_length=30,
        choices=ATTENDANCE_TYPES,
        verbose_name="نوع برنامه"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        verbose_name="وضعیت حضور"
    )

    date = models.DateField(
        verbose_name="تاریخ"
    )

    title = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="عنوان برنامه"
    )

    note = models.TextField(
        blank=True,
        verbose_name="توضیحات"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    class Meta:
        verbose_name = "حضور و غیاب"
        verbose_name_plural = "حضور و غیاب"
        ordering = ["-date"]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student",
                    "attendance_type",
                    "date"
                ],
                name="unique_student_attendance_per_type_date"
            )
        ]

    def __str__(self):
        return (
            f"{self.student} - "
            f"{self.get_attendance_type_display()} - "
            f"{self.date}"
        )





class CounselingSession(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="counseling_sessions",
        verbose_name="دانش‌آموز"
    )

    date = models.DateField(
        verbose_name="تاریخ جلسه"
    )

    summary = models.TextField(
        verbose_name="خلاصه جلسه"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_counseling_sessions",
        verbose_name="ثبت‌کننده"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    class Meta:
        verbose_name = "جلسه مشاوره"
        verbose_name_plural = "جلسات مشاوره"
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"جلسه مشاوره {self.student} - {self.date}"


