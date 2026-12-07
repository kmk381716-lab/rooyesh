from functools import wraps

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods
from home.utils.jalali import format_jalali_date

from .forms import MemberCreateForm, MemberPasswordChangeForm, TaskCreateForm
from .models import AshbahManager, AshbahMember, Task, TaskItem, TaskItemCompletion, TaskSubmission


PERSIAN_WEEKDAYS = (
    "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه",
    "جمعه", "شنبه", "یکشنبه",
)


def _group_tasks_by_day(tasks, *, use_submission_date=False):
    """Group tasks by the local day they were assigned or submitted."""
    buckets = {}

    for task in tasks:
        # Attach display-only Jalali strings for dashboard templates.
        task.due_date_jalali = format_jalali_date(task.due_date)
        stamp = None
        if use_submission_date and task.submission.submitted_at:
            stamp = task.submission.submitted_at
        if stamp is None:
            stamp = task.created_at

        if hasattr(stamp, "date"):
            if timezone.is_aware(stamp):
                stamp = timezone.localtime(stamp)
            group_date = stamp.date()
        else:
            group_date = stamp

        buckets.setdefault(group_date, []).append(task)

    today = timezone.localdate()
    groups = []
    for group_date in sorted(buckets, reverse=True):
        weekday = PERSIAN_WEEKDAYS[group_date.weekday()]
        date_text = format_jalali_date(group_date, "%Y/%m/%d")
        label = f"{weekday} · {date_text}"
        if group_date == today:
            label = f"امروز · {label}"
        elif (today - group_date).days == 1:
            label = f"دیروز · {label}"

        groups.append({
            "date": group_date,
            "date_label": label,
            "count": len(buckets[group_date]),
            "tasks": sorted(
                buckets[group_date],
                key=lambda item: item.created_at,
                reverse=True,
            ),
        })

    return groups


MANAGER_SESSION_KEY = "ashbah_manager_id"
MEMBER_SESSION_KEY = "ashbah_member_id"


def manager_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        manager = AshbahManager.objects.filter(
            pk=request.session.get(MANAGER_SESSION_KEY), is_active=True
        ).first()
        if not manager:
            request.session.pop(MANAGER_SESSION_KEY, None)
            return redirect("ashbah:manager_login")
        request.ashbah_manager = manager
        return view_func(request, *args, **kwargs)
    return wrapper


def member_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        member = AshbahMember.objects.filter(
            pk=request.session.get(MEMBER_SESSION_KEY), is_active=True
        ).first()
        if not member:
            request.session.pop(MEMBER_SESSION_KEY, None)
            return redirect("ashbah:member_login")
        request.ashbah_member = member
        if member.must_change_password and request.resolver_match.url_name != "password_change":
            return redirect("ashbah:password_change")
        return view_func(request, *args, **kwargs)
    return wrapper


def _start_session(request, key, account_id):
    request.session.pop(MANAGER_SESSION_KEY, None)
    request.session.pop(MEMBER_SESSION_KEY, None)
    request.session.cycle_key()
    request.session[key] = account_id
    request.session.set_expiry(60 * 60 * 12)


def home(request):
    manager_id = request.session.get(MANAGER_SESSION_KEY)
    if AshbahManager.objects.filter(pk=manager_id, is_active=True).exists():
        return redirect("ashbah:manager_dashboard")
    member = AshbahMember.objects.filter(
        pk=request.session.get(MEMBER_SESSION_KEY), is_active=True
    ).first()
    if member:
        return redirect("ashbah:password_change" if member.must_change_password else "ashbah:member_dashboard")
    return render(request, "ashbah/home.html")


@require_http_methods(["GET", "POST"])
def manager_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip().casefold()
        password = request.POST.get("password", "")
        manager = AshbahManager.objects.filter(username__iexact=username, is_active=True).first()
        if manager and manager.check_password(password):
            _start_session(request, MANAGER_SESSION_KEY, manager.pk)
            return redirect("ashbah:manager_dashboard")
        messages.error(request, "نام کاربری یا رمز عبور صحیح نیست.")
    return render(request, "ashbah/manager_login.html")


@require_http_methods(["GET", "POST"])
def member_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip().casefold()
        password = request.POST.get("password", "")
        member = AshbahMember.objects.filter(username__iexact=username, is_active=True).first()
        if member and member.check_password(password):
            _start_session(request, MEMBER_SESSION_KEY, member.pk)
            member.last_login = timezone.now()
            member.save(update_fields=["last_login"])
            return redirect("ashbah:password_change" if member.must_change_password else "ashbah:member_dashboard")
        messages.error(request, "نام کاربری یا رمز عبور صحیح نیست.")
    return render(request, "ashbah/member_login.html")


@require_POST
def manager_logout(request):
    request.session.pop(MANAGER_SESSION_KEY, None)
    request.session.cycle_key()
    return redirect("ashbah:home")


@require_POST
def member_logout(request):
    request.session.pop(MEMBER_SESSION_KEY, None)
    request.session.cycle_key()
    return redirect("ashbah:home")


@manager_required
def manager_dashboard(request):
    members = AshbahMember.objects.prefetch_related("tasks").order_by("full_name")
    all_tasks = list(
        Task.objects.select_related("member", "submission").order_by("-created_at")[:100]
    )

    waiting_for_member = [
        task for task in all_tasks
        if task.submission.status in {
            TaskSubmission.PENDING,
            TaskSubmission.IN_PROGRESS,
            TaskSubmission.REVISION,
        }
    ]
    waiting_for_manager = [
        task for task in all_tasks
        if task.submission.status == TaskSubmission.SUBMITTED
    ]
    approved_tasks = [
        task for task in all_tasks
        if task.submission.status == TaskSubmission.APPROVED
    ]

    context = {
        "manager": request.ashbah_manager,
        "members": members,
        "waiting_for_member_groups": _group_tasks_by_day(waiting_for_member),
        "waiting_for_manager_groups": _group_tasks_by_day(
            waiting_for_manager,
            use_submission_date=True,
        ),
        "approved_task_groups": _group_tasks_by_day(
            approved_tasks,
            use_submission_date=True,
        ),
        "member_count": AshbahMember.objects.count(),
        "active_member_count": AshbahMember.objects.filter(is_active=True).count(),
        "task_count": Task.objects.count(),
        "submitted_count": TaskSubmission.objects.filter(
            status=TaskSubmission.SUBMITTED
        ).count(),
    }
    return render(request, "ashbah/manager_dashboard.html", context)

@manager_required
@require_http_methods(["GET", "POST"])
def member_create(request):
    if request.method == "POST":
        form = MemberCreateForm(request.POST)
        if form.is_valid():
            member = form.save()
            messages.success(request, f"حساب {member.full_name} ساخته شد. در اولین ورود باید رمز را تغییر دهد.")
            return redirect("ashbah:manager_dashboard")
    else:
        form = MemberCreateForm()
    return render(request, "ashbah/member_create.html", {"form": form})


@manager_required
@require_POST
def member_toggle(request, member_id):
    member = get_object_or_404(AshbahMember, pk=member_id)
    member.is_active = not member.is_active
    member.save(update_fields=["is_active"])
    messages.success(request, "وضعیت حساب عضو بروزرسانی شد.")
    return redirect("ashbah:manager_dashboard")


@manager_required
@require_http_methods(["GET", "POST"])
def task_create(request):
    if request.method == "POST":
        form = TaskCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                task = form.save(commit=False)
                task.created_by = request.ashbah_manager
                task.save()
                submission = TaskSubmission.objects.create(task=task)
                if task.task_type == Task.CHECKLIST:
                    allowed_ids = set(
                        task.items.values_list("id", flat=True)
                    )

                    selected_ids = {
                        int(value)
                        for value in request.POST.getlist("checked_items")
                        if value.isdigit() and int(value) in allowed_ids
                    }

                    with transaction.atomic():

                        for item in task.items.all():
                            TaskItemCompletion.objects.update_or_create(
                                submission=submission,
                                item=item,
                                defaults={
                                    "is_completed": item.id in selected_ids
                                },
                            )

                        # ارسال مستقیم برای بررسی مربی
                        submission.status = TaskSubmission.SUBMITTED
                        submission.submitted_at = timezone.now()

                        submission.save(update_fields=[
                            "status",
                            "submitted_at",
                            "updated_at",
                        ])

                    messages.success(
                        request,
                        "تسک با موفقیت برای مربی ارسال شد."
                    )
            messages.success(request, "تسک با موفقیت برای عضو ثبت شد.")
            return redirect("ashbah:manager_dashboard")
    else:
        form = TaskCreateForm()
    return render(request, "ashbah/task_form.html", {"form": form})


@manager_required
@require_http_methods(["GET", "POST"])
def manager_task_detail(request, task_id):
    task = get_object_or_404(
        Task.objects.select_related("member", "submission").prefetch_related("items", "submission__completed_items"),
        pk=task_id,
    )
    submission = task.submission
    if request.method == "POST":
        action = request.POST.get("action")
        note = request.POST.get("review_note", "").strip()
        if action not in {"approve", "revision"}:
            messages.error(request, "درخواست بررسی نامعتبر است.")
        elif action == "approve" and submission.status != TaskSubmission.SUBMITTED:
            messages.error(request, "فقط تسک ارسال‌شده قابل تأیید است.")
        else:
            submission.status = TaskSubmission.APPROVED if action == "approve" else TaskSubmission.REVISION
            submission.review_note = note
            submission.reviewed_at = timezone.now()
            submission.save(update_fields=["status", "review_note", "reviewed_at", "updated_at"])
            messages.success(request, "نتیجه بررسی ثبت شد.")
        return redirect("ashbah:manager_task_detail", task_id=task.id)
    completed_ids = set(submission.completed_items.filter(is_completed=True).values_list("item_id", flat=True))
    return render(request, "ashbah/manager_task_detail.html", {
        "task": task,
        "submission": submission,
        "completed_ids": completed_ids,
        "due_date_jalali": format_jalali_date(task.due_date),
        "submitted_at_jalali": format_jalali_date(submission.submitted_at),
    })


@member_required
def member_dashboard(request):
    member = request.ashbah_member
    all_tasks = list(
        Task.objects.filter(member=member)
        .select_related("submission")
        .prefetch_related("items", "submission__completed_items")
        .order_by("-created_at")
    )

    unfinished_tasks = [
        task for task in all_tasks
        if task.submission.status in {
            TaskSubmission.PENDING,
            TaskSubmission.IN_PROGRESS,
            TaskSubmission.REVISION,
        }
    ]
    sent_tasks = [
        task for task in all_tasks
        if task.submission.status in {
            TaskSubmission.SUBMITTED,
            TaskSubmission.APPROVED,
        }
    ]

    context = {
        "member": member,
        "total_tasks": len(all_tasks),
        "pending_tasks": len(unfinished_tasks),
        "completed_tasks": sum(
            1 for task in all_tasks
            if task.submission.status == TaskSubmission.APPROVED
        ),
        "sent_tasks_count": len(sent_tasks),
        "unfinished_task_groups": _group_tasks_by_day(unfinished_tasks),
        "sent_task_groups": _group_tasks_by_day(
            sent_tasks,
            use_submission_date=True,
        ),
    }
    return render(request, "ashbah/member_dashboard.html", context)

@member_required
@require_http_methods(["GET", "POST"])
def member_task_detail(request, task_id):
    task = get_object_or_404(
        Task.objects.select_related("submission").prefetch_related("items", "submission__completed_items"),
        pk=task_id,
        member=request.ashbah_member,
    )
    submission = task.submission
    if request.method == "POST":
        if submission.status in {TaskSubmission.SUBMITTED, TaskSubmission.APPROVED}:
            messages.info(request, "این تسک قبلاً ارسال شده و منتظر بررسی یا تأیید است.")
            return redirect("ashbah:member_task_detail", task_id=task.id)
        if task.task_type == Task.CHECKLIST:
            allowed_ids = set(task.items.values_list("id", flat=True))
            selected_ids = {int(v) for v in request.POST.getlist("checked_items") if v.isdigit() and int(v) in allowed_ids}
            with transaction.atomic():
                for item in task.items.all():
                    TaskItemCompletion.objects.update_or_create(
                        submission=submission, item=item,
                        defaults={"is_completed": item.id in selected_ids},
                    )
                if allowed_ids and selected_ids == allowed_ids:
                    submission.status = TaskSubmission.SUBMITTED
                    submission.submitted_at = timezone.now()
                elif selected_ids:
                    submission.status = TaskSubmission.IN_PROGRESS
                    submission.submitted_at = None
                else:
                    submission.status = TaskSubmission.PENDING
                    submission.submitted_at = None
                submission.save(update_fields=["status", "submitted_at", "updated_at"])
            messages.success(request, "همه موارد انجام شد و تسک ارسال شد." if submission.status == TaskSubmission.SUBMITTED else "پیشرفت تسک ذخیره شد.")
        else:
            answer = request.POST.get("written_answer", "").strip()
            if not answer:
                messages.error(request, "پاسخ متنی را بنویسید و سپس ارسال کنید.")
                return redirect("ashbah:member_task_detail", task_id=task.id)
            submission.written_answer = answer
            submission.status = TaskSubmission.SUBMITTED
            submission.submitted_at = timezone.now()
            submission.save(update_fields=["written_answer", "status", "submitted_at", "updated_at"])
            messages.success(request, "پاسخ تو برای بررسی ارسال شد.")
        return redirect("ashbah:member_task_detail", task_id=task.id)
    completed_ids = set(submission.completed_items.filter(is_completed=True).values_list("item_id", flat=True))
    locked = submission.status in {TaskSubmission.SUBMITTED, TaskSubmission.APPROVED}
    return render(request, "ashbah/member_task_detail.html", {
        "member": request.ashbah_member,
        "task": task,
        "submission": submission,
        "completed_ids": completed_ids,
        "is_locked": locked,
        "due_date_jalali": format_jalali_date(task.due_date),
        "submitted_at_jalali": format_jalali_date(submission.submitted_at),
    })


@member_required
@require_http_methods(["GET", "POST"])
def password_change(request):
    member = request.ashbah_member
    if request.method == "POST":
        form = MemberPasswordChangeForm(request.POST, member=member)
        if form.is_valid():
            member.set_password(form.cleaned_data["new_password1"])
            member.must_change_password = False
            member.save(update_fields=["password", "must_change_password"])
            request.session.cycle_key()
            messages.success(request, "رمز عبور با موفقیت تغییر کرد.")
            return redirect("ashbah:member_dashboard")
    else:
        form = MemberPasswordChangeForm(member=member)
    return render(request, "ashbah/password_change.html", {"form": form, "member": member})
