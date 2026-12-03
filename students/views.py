from functools import wraps
from decimal import Decimal
from django.contrib.auth import (
    authenticate,
    login as auth_login,
    logout as auth_logout,
    update_session_auth_hash,
)
from django.http import HttpResponseForbidden
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils import timezone
from django.core.exceptions import ValidationError
from home.utils.jalali import parse_jalali_date
from django.db.models import Count, Prefetch, Q
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Q
from .forms import (
    StudentCreateForm,
    StudentGroupForm,
    CounselingSessionForm,
)
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from .forms import (
    StudentCreateForm,
    StudentGroupForm,
    CounselingSessionForm,
    StudentUpdateForm,
)


from .models import (
    Attendance,
    Student,
    StudentGroup,
    CounselingSession,
)
from django.db.models import Count, Prefetch, Q
from .forms import (
    StudentCreateForm,
    StudentGroupForm,
    CounselingSessionForm,
    StudentUpdateForm,
    StudentPortalCreateForm,
    StudentPortalPasswordResetForm,
    StudentPortalPasswordChangeForm,
)
# --------------------------------------------------
# بررسی دسترسی
# --------------------------------------------------

def can_manage_students(user):
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.groups.filter(name="مربیان").exists()
        )
    )


def get_coach_students(user):

    students = Student.objects.all()

    if not user.is_superuser:
        students = students.filter(coach=user)

    return students


# --------------------------------------------------
# لیست دانش‌آموزان
# --------------------------------------------------

@user_passes_test(can_manage_students, login_url="/coaches/login/")
def student_list(request):

    students = get_coach_students(request.user)

    return render(
        request,
        "students/student_list.html",
        {
            "students": students
        }
    )


# --------------------------------------------------
# افزودن دانش‌آموز
# --------------------------------------------------

@user_passes_test(can_manage_students, login_url="/coaches/login/")
def student_create(request):

    if request.method == "POST":

        form = StudentCreateForm(request.POST)

        if form.is_valid():

            from finance.models import (
                Charge,
                MembershipFeeSetting,
            )

            with transaction.atomic():

                student = form.save(commit=False)
                student.coach = request.user
                student.save()

                setting = MembershipFeeSetting.objects.filter(
                    is_active=True
                ).order_by("-updated_at").first()

                if setting and setting.amount > 0:

                    Charge.objects.create(
                        student=student,
                        charge_type="membership",
                        title="حق عضویت",
                        amount=setting.amount,
                        description="حق عضویت بر اساس مبلغ تعیین‌شده توسط مدیر اصلی.",
                        created_by=request.user,
                    )

            messages.success(
                request,
                "دانش‌آموز با موفقیت ثبت شد."
            )

            return redirect("students:list")

    else:

        form = StudentCreateForm()

    return render(
        request,
        "students/student_create.html",
        {
            "form": form
        }
    )


# --------------------------------------------------
# جزئیات دانش‌آموز
# --------------------------------------------------

@user_passes_test(can_manage_students, login_url="/coaches/login/")
def student_detail(request, student_id):

    student = get_object_or_404(
        get_coach_students(request.user),
        id=student_id
    )

    attendances = Attendance.objects.filter(
        student=student
    ).order_by("-date")

    summary = attendances.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status="present")),
        absent=Count("id", filter=Q(status="absent")),
        excused=Count("id", filter=Q(status="excused")),
        heyat=Count("id", filter=Q(attendance_type="heyat")),
        weekly_class=Count("id", filter=Q(attendance_type="weekly_class")),
        ordo=Count("id", filter=Q(attendance_type="ordo")),
    )

    type_summary = {}

    for attendance_type in (
        "heyat",
        "weekly_class",
        "ordo"
    ):

        type_summary[attendance_type] = attendances.filter(
            attendance_type=attendance_type
        ).aggregate(
            total=Count("id"),
            present=Count("id", filter=Q(status="present")),
            absent=Count("id", filter=Q(status="absent")),
            excused=Count("id", filter=Q(status="excused")),
        )

    return render(
        request,
        "students/student_detail.html",
        {
            "student": student,
            "attendances": attendances,
            "summary": summary,
            "type_summary": type_summary,
        }
    )

# ==================================================
# ایجاد حساب کاربری دانش‌آموز
# ==================================================

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
def student_portal_account_create(request, student_id):

    if request.method != "POST":
        return redirect(
            "students:detail",
            student_id=student_id
        )

    # مربی فقط دانش‌آموزان خودش را می‌تواند مدیریت کند
    student = get_object_or_404(
        get_coach_students(request.user),
        id=student_id
    )

    # جلوگیری از ساخت حساب تکراری برای دانش‌آموز
    if student.portal_user_id:

        messages.error(
            request,
            "این دانش‌آموز از قبل حساب کاربری دارد."
        )

        return redirect(
            "students:detail",
            student_id=student.id
        )

    form = StudentPortalCreateForm(
        request.POST,
        student=student
    )

    if not form.is_valid():

        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)

        return redirect(
            "students:detail",
            student_id=student.id
        )

    UserModel = get_user_model()

    try:

        with transaction.atomic():

            # بررسی مجدد برای جلوگیری از ایجاد حساب هم‌زمان
            student = get_object_or_404(
                get_coach_students(request.user).select_for_update(),
                id=student_id
            )

            if student.portal_user_id:

                messages.error(
                    request,
                    "برای این دانش‌آموز حساب کاربری قبلاً ایجاد شده است."
                )

                return redirect(
                    "students:detail",
                    student_id=student.id
                )

            # ایجاد حساب با سیستم احراز هویت Django
            portal_user = UserModel.objects.create_user(
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password1"],
                first_name=student.first_name,
                last_name=student.last_name,
                is_staff=False,
                is_superuser=False,
                is_active=student.is_active,
            )

            # اطمینان از نداشتن دسترسی گروهی یا مدیریتی
            portal_user.groups.clear()
            portal_user.user_permissions.clear()

            # رمز اولیه موقت است؛ دانش‌آموز باید پس از ورود آن را عوض کند.
            student.portal_user = portal_user
            student.must_change_password = True

            student.save(
                update_fields=["portal_user", "must_change_password"]
            )

        messages.success(
            request,
            "حساب کاربری دانش‌آموز با موفقیت ایجاد شد."
        )

    except IntegrityError:

        messages.error(
            request,
            "نام کاربری تکراری است یا حساب این دانش‌آموز هم‌زمان ایجاد شده است."
        )

    return redirect(
        "students:detail",
        student_id=student.id
    )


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


# --------------------------------------------------
# ثبت حضور و غیاب
# --------------------------------------------------

@user_passes_test(can_manage_students, login_url="/coaches/login/")
def attendance_create(request):

    students = get_coach_students(request.user).filter(
        is_active=True
    ).order_by(
        "first_name",
        "last_name"
    )

    if request.method == "POST":

        attendance_type = request.POST.get("attendance_type")
        attendance_date = request.POST.get("date")
        title = request.POST.get("title", "").strip()

        valid_types = {
            "heyat",
            "weekly_class",
            "ordo"
        }

        if attendance_type not in valid_types:

            return render(
                request,
                "students/attendance_create.html",
                {
                    "students": students,
                    "error": "نوع برنامه نامعتبر است.",
                    "today": timezone.localdate(),
                }
            )

        if len(title) > 200:

            return render(
                request,
                "students/attendance_create.html",
                {
                    "students": students,
                    "error": "عنوان برنامه نباید بیشتر از ۲۰۰ کاراکتر باشد.",
                    "today": timezone.localdate(),
                }
            )

        try:

            attendance_date = parse_jalali_date(attendance_date)

        except (TypeError, ValueError, ValidationError):

            return render(
                request,
                "students/attendance_create.html",
                {
                    "students": students,
                    "error": "تاریخ وارد شده صحیح نیست.",
                    "today": timezone.localdate(),
                }
            )

        try:

            with transaction.atomic():

                for student in students:

                    status = request.POST.get(
                        f"status_{student.id}"
                    )

                    if status not in {
                        "present",
                        "absent",
                        "excused"
                    }:
                        continue

                    Attendance.objects.update_or_create(
                        student=student,
                        attendance_type=attendance_type,
                        date=attendance_date,
                        defaults={
                            "status": status,
                            "title": title,
                        }
                    )

        except Exception:

            return render(
                request,
                "students/attendance_create.html",
                {
                    "students": students,
                    "error": "خطا در ثبت حضور و غیاب. لطفاً دوباره تلاش کنید.",
                    "today": timezone.localdate(),
                }
            )

        messages.success(
            request,
            "حضور و غیاب با موفقیت ثبت شد."
        )

        return redirect("students:attendance_create")

    return render(
        request,
        "students/attendance_create.html",
        {
            "students": students,
            "today": timezone.localdate(),
        }
    )


# --------------------------------------------------
# حذف کامل دانش‌آموز
# --------------------------------------------------


from django.db import transaction
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import get_object_or_404, redirect
from django.db.models import ProtectedError

from .models import Student


@user_passes_test(can_manage_students, login_url="/coaches/login/")
def student_delete(request, student_id):

    if request.method != "POST":
        return redirect("students:list")

    student = get_object_or_404(
        get_coach_students(request.user),
        id=student_id
    )

    try:

        from finance.models import Charge, Payment

        with transaction.atomic():

            # پیدا کردن تمام بدهی‌های دانش‌آموز
            charges = Charge.objects.filter(
                student=student
            )

            # حذف پرداخت‌های وابسته به بدهی‌ها
            Payment.objects.filter(
                charge__in=charges
            ).delete()

            # حذف بدهی‌ها
            charges.delete()

            # حذف حضور و غیاب
            student.attendances.all().delete()

            # حذف کامل دانش‌آموز
            student.delete()

        messages.success(
            request,
            "دانش‌آموز و تمام اطلاعات وابسته با موفقیت حذف شدند."
        )

    except ProtectedError:

        messages.error(
            request,
            "به دلیل وجود اطلاعات وابسته محافظت‌شده، حذف انجام نشد."
        )

    except Exception:

        messages.error(
            request,
            "خطایی هنگام حذف دانش‌آموز رخ داد."
        )

    return redirect("students:list")

# --------------------------------------------------
# مدیریت گروه‌ها
# --------------------------------------------------

@user_passes_test(
    lambda user: user.is_authenticated and user.is_superuser,
    login_url="/coaches/login/"
)
def group_management(request):

    groups = StudentGroup.objects.all()

    return render(
        request,
        "students/group_management.html",
        {
            "groups": groups
        }
    )


# --------------------------------------------------
# ایجاد گروه
# --------------------------------------------------

@user_passes_test(
    lambda user: user.is_authenticated and user.is_superuser,
    login_url="/coaches/login/"
)
def group_create(request):

    if request.method == "POST":

        form = StudentGroupForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "گروه با موفقیت ایجاد شد."
            )

            return redirect("students:group_management")

    else:

        form = StudentGroupForm()

    return render(
        request,
        "students/group_form.html",
        {
            "form": form,
            "title": "افزودن گروه"
        }
    )


# --------------------------------------------------
# ویرایش گروه
# --------------------------------------------------

@user_passes_test(
    lambda user: user.is_authenticated and user.is_superuser,
    login_url="/coaches/login/"
)
def group_edit(request, group_id):

    group = get_object_or_404(
        StudentGroup,
        id=group_id
    )

    if request.method == "POST":

        form = StudentGroupForm(
            request.POST,
            instance=group
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "گروه با موفقیت ویرایش شد."
            )

            return redirect("students:group_management")

    else:

        form = StudentGroupForm(instance=group)

    return render(
        request,
        "students/group_form.html",
        {
            "form": form,
            "title": "ویرایش گروه"
        }
    )


# --------------------------------------------------
# فعال و غیرفعال کردن گروه
# --------------------------------------------------

@user_passes_test(
    lambda user: user.is_authenticated and user.is_superuser,
    login_url="/coaches/login/"
)
def group_toggle(request, group_id):

    if request.method != "POST":
        return redirect("students:group_management")

    group = get_object_or_404(
        StudentGroup,
        id=group_id
    )

    group.is_active = not group.is_active

    group.save(
        update_fields=["is_active"]
    )

    return redirect("students:group_management")


# --------------------------------------------------
# مشاهده همه دانش‌آموزان
# --------------------------------------------------

@user_passes_test(
    lambda user: user.is_authenticated and user.is_superuser,
    login_url="/coaches/login/"
)
# --------------------------------------------------
# محاسبه آمار هر دانش‌آموز
# --------------------------------------------------

def set_student_summary(student):

    # تعداد جلسات مشاوره
    student.counseling_count = len(
        student.counseling_sessions.all()
    )

    # تعداد غیبت‌ها
    attendances = student.attendances.all()

    student.absence_count = sum(
        1 for attendance in attendances
        if attendance.status == "absent"
    )

    # محاسبه بدهی باقی‌مانده
    total_debt = 0

    for charge in student.charges.all():

        paid_amount = sum(
            payment.amount
            for payment in charge.payments.all()
        )

        remaining = max(
            charge.amount - paid_amount,
            0
        )

        total_debt += remaining

    student.total_debt = total_debt


# --------------------------------------------------
# مشاهده همه دانش‌آموزان
# --------------------------------------------------

# --------------------------------------------------
# محاسبه آمار هر دانش‌آموز
# --------------------------------------------------

def set_student_summary(student):

    # تعداد جلسات مشاوره
    student.counseling_count = len(
        student.counseling_sessions.all()
    )

    # تعداد غیبت‌ها
    student.absence_count = sum(
        1
        for attendance in student.attendances.all()
        if attendance.status == "absent"
    )

    # محاسبه بدهی باقی‌مانده
    total_debt = 0

    for charge in student.charges.all():

        paid_amount = sum(
            payment.amount
            for payment in charge.payments.all()
        )

        remaining = max(
            charge.amount - paid_amount,
            0
        )

        total_debt += remaining

    student.total_debt = total_debt


# --------------------------------------------------
# مشاهده همه دانش‌آموزان
# --------------------------------------------------
@user_passes_test(
    lambda user: user.is_authenticated and user.is_superuser,
    login_url="/coaches/login/"
)
def all_students(request):

    student_queryset = Student.objects.select_related(
        "coach"
    ).annotate(
        heyat_absence_count=Count(
            "attendances",
            filter=Q(
                attendances__attendance_type="heyat",
                attendances__status="absent"
            )
        ),
        class_absence_count=Count(
            "attendances",
            filter=Q(
                attendances__attendance_type="weekly_class",
                attendances__status="absent"
            )
        ),
        ordo_absence_count=Count(
            "attendances",
            filter=Q(
                attendances__attendance_type="ordo",
                attendances__status="absent"
            )
        )
    ).prefetch_related(
        "counseling_sessions",
        "attendances",
        "charges__payments",
    )

    groups = StudentGroup.objects.prefetch_related(
        Prefetch(
            "students",
            queryset=student_queryset
        )
    ).all()

    ungrouped_students = student_queryset.filter(
        group__isnull=True
    ).order_by(
        "first_name",
        "last_name"
    )

    # محاسبه آمار دانش‌آموزان گروه‌ها
    for group in groups:
        for student in group.students.all():
            set_student_summary(student)

    # محاسبه آمار دانش‌آموزان بدون گروه
    for student in ungrouped_students:
        set_student_summary(student)

    return render(
        request,
        "students/all_students.html",
        {
            "groups": groups,
            "ungrouped_students": ungrouped_students,
        }
    )
# --------------------------------------------------
# ثبت جلسه مشاوره
# --------------------------------------------------

# --------------------------------------------------
# ثبت جلسه مشاوره
# --------------------------------------------------

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
def counseling_session_create(request):

    if request.method == "POST":

        form = CounselingSessionForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            session = form.save(commit=False)
            session.created_by = request.user
            session.save()

            messages.success(
                request,
                "جلسه مشاوره با موفقیت ثبت شد."
            )

            return redirect(
                "students:counseling_session_detail",
                session_id=session.id
            )

    else:

        form = CounselingSessionForm(
            user=request.user,
            initial={
                "date": timezone.localdate()
            }
        )

    return render(
        request,
        "students/counseling_session_create.html",
        {
            "form": form,
        }
    )


# --------------------------------------------------
# آرشیو و جست‌وجوی جلسات مشاوره
# --------------------------------------------------

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
def counseling_session_list(request):

    students = get_coach_students(request.user)

    sessions = CounselingSession.objects.filter(
        student__in=students
    ).select_related(
        "student",
        "student__group",
        "created_by"
    ).order_by(
        "-date",
        "-created_at"
    )

    query = request.GET.get("q", "").strip()

    if query:

        for term in query.split():

            sessions = sessions.filter(
                Q(student__first_name__icontains=term)
                | Q(student__last_name__icontains=term)
                | Q(summary__icontains=term)
                | Q(student__group__name__icontains=term)
            )

    total_sessions = sessions.count()

    paginator = Paginator(sessions, 12)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "students/counseling_session_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "total_sessions": total_sessions,
        }
    )


# --------------------------------------------------
# مشاهده جزئیات جلسه مشاوره
# --------------------------------------------------

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
def counseling_session_detail(request, session_id):

    sessions = CounselingSession.objects.filter(
        student__in=get_coach_students(request.user)
    ).select_related(
        "student",
        "student__group",
        "created_by"
    )

    session = get_object_or_404(
        sessions,
        id=session_id
    )

    return render(
        request,
        "students/counseling_session_detail.html",
        {
            "session": session,
        }
    )

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
def student_note_update(request, student_id):

    if request.method != "POST":
        return redirect(
            "students:detail",
            student_id=student_id
        )

    if request.user.is_superuser:
        student = get_object_or_404(
            Student,
            id=student_id
        )
    else:
        student = get_object_or_404(
            Student,
            id=student_id,
            coach=request.user
        )

    student.status_note = request.POST.get(
        "status_note",
        ""
    ).strip()

    student.save(
        update_fields=["status_note"]
    )

    messages.success(
        request,
        "توضیحات دانش‌آموز با موفقیت ذخیره شد."
    )

    return redirect(
        "students:detail",
        student_id=student.id
    )
@user_passes_test(can_manage_students, login_url="/coaches/login/")
def student_list(request):

    students = get_coach_students(request.user)

    students = students.select_related(
        "group"
    ).annotate(
        heyat_absence_count=Count(
            "attendances",
            filter=Q(
                attendances__attendance_type="heyat",
                attendances__status="absent"
            )
        ),
        class_absence_count=Count(
            "attendances",
            filter=Q(
                attendances__attendance_type="weekly_class",
                attendances__status="absent"
            )
        ),
        ordo_absence_count=Count(
            "attendances",
            filter=Q(
                attendances__attendance_type="ordo",
                attendances__status="absent"
            )
        )
    )

    return render(
        request,
        "students/student_list.html",
        {
            "students": students
        }
    )



# --------------------------------------------------
# ویرایش اطلاعات دانش‌آموز
# --------------------------------------------------

@user_passes_test(
    can_manage_students,
    login_url="/coaches/login/"
)
def student_update(request, student_id):

    # رعایت سطح دسترسی مربی و مدیر کل
    student = get_object_or_404(
        get_coach_students(request.user).select_related("group"),
        id=student_id
    )

    if request.method == "POST":

        form = StudentUpdateForm(
            request.POST,
            instance=student
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "اطلاعات دانش‌آموز با موفقیت ویرایش شد."
            )

            return redirect(
                "students:detail",
                student_id=student.id
            )

    else:

        form = StudentUpdateForm(
            instance=student
        )

    return render(
        request,
        "students/student_edit.html",
        {
            "student": student,
            "form": form,
        }
    )


# ==================================================
# پنل اختصاصی دانش‌آموز
# ==================================================


# --------------------------------------------------
# ورود دانش‌آموز
# --------------------------------------------------

def student_portal_login(request):

    # اگر دانش‌آموز قبلاً وارد شده است
    if request.user.is_authenticated:

        try:
            student = request.user.student_profile
        except Student.DoesNotExist:
            student = None

        if (
            student
            and student.is_active
            and request.user.is_active
            and not request.user.is_staff
            and not request.user.is_superuser
        ):
            if student.must_change_password:
                return redirect("students:portal_change_password")
            return redirect("students:portal_dashboard")

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            try:
                student = user.student_profile
            except Student.DoesNotExist:
                student = None

            # فقط حساب متصل به دانش‌آموز اجازه ورود دارد
            if (
                student
                and student.is_active
                and user.is_active
                and not user.is_staff
                and not user.is_superuser
            ):

                auth_login(request, user)

                if student.must_change_password:
                    return redirect("students:portal_change_password")

                return redirect("students:portal_dashboard")

        messages.error(
            request,
            "نام کاربری یا رمز عبور صحیح نیست."
        )

    return render(
        request,
        "students/portal/login.html"
    )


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


# --------------------------------------------------
# کنترل دسترسی اختصاصی دانش‌آموز
# --------------------------------------------------

def student_portal_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect("students:portal_login")

        # جلوگیری از ورود مربی و مدیر به پنل دانش‌آموز
        if request.user.is_staff or request.user.is_superuser:
            return HttpResponseForbidden(
                "شما اجازه دسترسی به پنل دانش‌آموز را ندارید."
            )

        try:
            student = request.user.student_profile

        except Student.DoesNotExist:
            return HttpResponseForbidden(
                "این حساب به هیچ دانش‌آموزی متصل نیست."
            )

        # بررسی فعال بودن حساب و پرونده دانش‌آموز
        if not request.user.is_active or not student.is_active:

            auth_logout(request)

            messages.error(
                request,
                "حساب کاربری شما غیرفعال است."
            )

            return redirect("students:portal_login")

        # تا زمان تعیین رمز شخصی، دسترسی به بخش‌های پنل مسدود است.
        if student.must_change_password:
            return redirect("students:portal_change_password")

        request.student = student

        return view_func(request, *args, **kwargs)

    return wrapper

# --------------------------------------------------
# داشبورد اصلی دانش‌آموز
# --------------------------------------------------

@student_portal_required
def student_portal_dashboard(request):

    student = request.student

    # -------------------------------
    # آمار حضور و غیاب
    # -------------------------------

    attendance_queryset = Attendance.objects.filter(
        student=student
    )

    summary = attendance_queryset.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status="present")),
        absent=Count("id", filter=Q(status="absent")),
        excused=Count("id", filter=Q(status="excused")),
    )

    recent_attendances = attendance_queryset.order_by(
        "-date",
        "-created_at"
    )[:10]

    # -------------------------------
    # محاسبه وضعیت مالی دانش‌آموز
    # -------------------------------

    charges = student.charges.prefetch_related(
        "payments"
    ).all()

    charge_details = []

    total_charge = Decimal("0")
    total_paid = Decimal("0")
    total_debt = Decimal("0")

    for charge in charges:

        paid_amount = sum(
            (
                payment.amount
                for payment in charge.payments.all()
            ),
            Decimal("0")
        )

        remaining = max(
            charge.amount - paid_amount,
            Decimal("0")
        )

        total_charge += charge.amount
        total_paid += paid_amount
        total_debt += remaining

        charge_details.append({
            "title": charge.title,
            "amount": charge.amount,
            "paid": paid_amount,
            "remaining": remaining,
        })

    # -------------------------------
    # ارسال اطلاعات به قالب
    # -------------------------------

    return render(
        request,
        "students/portal/dashboard.html",
        {
            "student": student,
            "summary": summary,
            "attendances": recent_attendances,

            "charge_details": charge_details,
            "total_charge": total_charge,
            "total_paid": total_paid,
            "total_debt": total_debt,

        }
    )
# --------------------------------------------------
# خروج دانش‌آموز
# --------------------------------------------------

@require_POST
def student_portal_logout(request):

    auth_logout(request)

    return redirect("students:portal_login")