from pathlib import Path
import textwrap

ROOT = Path(__file__).resolve().parent

FILES = {
    "ashbah/__init__.py": "",
    "ashbah/apps.py": r'''
from django.apps import AppConfig


class AshbahConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "ashbah"
    verbose_name = "سامانه اشباح"
''',
    "ashbah/models.py": r'''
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
''',
    "ashbah/forms.py": r'''
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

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
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["member"].queryset = AshbahMember.objects.filter(is_active=True).order_by("full_name")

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
''',
    "ashbah/views.py": r'''
from functools import wraps

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods

from .forms import MemberCreateForm, MemberPasswordChangeForm, TaskCreateForm
from .models import AshbahManager, AshbahMember, Task, TaskItem, TaskItemCompletion, TaskSubmission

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
    tasks = Task.objects.select_related("member", "submission").order_by("-created_at")[:10]
    context = {
        "manager": request.ashbah_manager,
        "members": members,
        "tasks": tasks,
        "member_count": AshbahMember.objects.count(),
        "active_member_count": AshbahMember.objects.filter(is_active=True).count(),
        "task_count": Task.objects.count(),
        "submitted_count": TaskSubmission.objects.filter(status=TaskSubmission.SUBMITTED).count(),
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
                    for position, title in enumerate(form.cleaned_data["checklist_items"], start=1):
                        item = TaskItem.objects.create(task=task, title=title, position=position)
                        TaskItemCompletion.objects.create(submission=submission, item=item)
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
        "task": task, "submission": submission, "completed_ids": completed_ids,
    })


@member_required
def member_dashboard(request):
    member = request.ashbah_member
    tasks = Task.objects.filter(member=member).select_related("submission").prefetch_related("items", "submission__completed_items")
    return render(request, "ashbah/member_dashboard.html", {
        "member": member,
        "tasks": tasks,
        "total_tasks": tasks.count(),
        "pending_tasks": tasks.filter(submission__status__in=[TaskSubmission.PENDING, TaskSubmission.IN_PROGRESS, TaskSubmission.REVISION]).count(),
        "completed_tasks": tasks.filter(submission__status=TaskSubmission.APPROVED).count(),
    })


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
        "member": request.ashbah_member, "task": task, "submission": submission,
        "completed_ids": completed_ids, "is_locked": locked,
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
''',
    "ashbah/urls.py": r'''
from django.urls import path
from . import views

app_name = "ashbah"

urlpatterns = [
    path("", views.home, name="home"),
    path("manager/login/", views.manager_login, name="manager_login"),
    path("manager/logout/", views.manager_logout, name="manager_logout"),
    path("manager/", views.manager_dashboard, name="manager_dashboard"),
    path("manager/members/create/", views.member_create, name="member_create"),
    path("manager/members/<int:member_id>/toggle/", views.member_toggle, name="member_toggle"),
    path("manager/tasks/create/", views.task_create, name="task_create"),
    path("manager/tasks/<int:task_id>/", views.manager_task_detail, name="manager_task_detail"),
    path("login/", views.member_login, name="member_login"),
    path("logout/", views.member_logout, name="member_logout"),
    path("dashboard/", views.member_dashboard, name="member_dashboard"),
    path("tasks/<int:task_id>/", views.member_task_detail, name="member_task_detail"),
    path("password/change/", views.password_change, name="password_change"),
]
''',
    "ashbah/management/__init__.py": "",
    "ashbah/management/commands/__init__.py": "",
    "ashbah/management/commands/create_ashbah_manager.py": r'''
from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from ashbah.models import AshbahManager


class Command(BaseCommand):
    help = "Create an Ashbah manager account."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--name", default="آقا نیما")

    def handle(self, *args, **options):
        username = options["username"].strip().casefold()
        display_name = options["name"].strip() or "مدیر اشباح"
        if not username:
            raise CommandError("نام کاربری نمی‌تواند خالی باشد.")
        if AshbahManager.objects.filter(username__iexact=username).exists():
            raise CommandError("این نام کاربری مدیر اشباح از قبل وجود دارد.")
        password = getpass("رمز عبور مدیر اشباح: ")
        confirmation = getpass("تکرار رمز عبور: ")
        if password != confirmation:
            raise CommandError("دو رمز واردشده یکسان نیستند.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages))
        manager = AshbahManager(username=username, display_name=display_name)
        manager.set_password(password)
        manager.save()
        self.stdout.write(self.style.SUCCESS(f"حساب «{display_name}» با نام کاربری {username} ساخته شد."))
''',
    "ashbah/templates/ashbah/base.html": r'''
{% load static %}
<!doctype html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0b0b12">
  <title>{% block title %}اشباح{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'ashbah/css/ashbah.css' %}">
</head>
<body>
<div class="shell">
  <header class="topbar">
    <a class="brand" href="{% url 'ashbah:home' %}"><span class="brand-mark">ا</span><span><b>اشباح</b><small>سامانه اختصاصی گروه</small></span></a>
    <nav>
      {% if request.session.ashbah_manager_id %}
        <a href="{% url 'ashbah:manager_dashboard' %}">داشبورد مدیریت</a>
        <form method="post" action="{% url 'ashbah:manager_logout' %}">{% csrf_token %}<button class="logout">خروج</button></form>
      {% elif request.session.ashbah_member_id %}
        <a href="{% url 'ashbah:member_dashboard' %}">پنل من</a>
        <form method="post" action="{% url 'ashbah:member_logout' %}">{% csrf_token %}<button class="logout">خروج</button></form>
      {% else %}
        <a href="{% url 'ashbah:member_login' %}">ورود اعضا</a><a href="{% url 'ashbah:manager_login' %}">ورود مدیریت</a>
      {% endif %}
    </nav>
  </header>
  <main>
    {% if messages %}<div class="messages">{% for message in messages %}<div class="message {{ message.tags }}">{{ message }}</div>{% endfor %}</div>{% endif %}
    {% block content %}{% endblock %}
  </main>
  <footer><span>اشباح · فضای اختصاصی اعضای گروه</span><small>PRIVATE SPACE</small></footer>
</div>
</body>
</html>
''',
    "ashbah/templates/ashbah/home.html": r'''
{% extends "ashbah/base.html" %}
{% block title %}اشباح | فضای اختصاصی گروه{% endblock %}
{% block content %}
<section class="hero"><div class="eyebrow">● PRIVATE GROUP PLATFORM</div><div class="hero-mark">ا</div>
<h1>اینجا فضای <span>اشباح</span> است.</h1>
<p>فضایی اختصاصی برای پیگیری مسیر، انجام مأموریت‌ها و ثبت تلاش‌های اعضای گروه.</p>
<div class="actions"><a class="btn primary" href="{% url 'ashbah:member_login' %}">ورود اعضا ←</a><a class="btn ghost" href="{% url 'ashbah:manager_login' %}">ورود مدیریت</a></div>
<small class="hint">دسترسی فقط برای اعضایی فعال است که مدیر گروه حسابشان را ساخته باشد.</small></section>
<section class="features"><article><small>01</small><h3>مسیر شخصی</h3><p>هر عضو فضای اختصاصی و فهرست فعالیت‌های خودش را دارد.</p></article><article><small>02</small><h3>مأموریت‌های روزانه</h3><p>فعالیت‌ها می‌توانند چک‌لیستی یا متنی باشند.</p></article><article><small>03</small><h3>پیگیری پیشرفت</h3><p>ارسال فعالیت‌ها و نتیجه بررسی مدیر در یک جا ثبت می‌شود.</p></article></section>
{% endblock %}
''',
    "ashbah/templates/ashbah/manager_login.html": r'''
{% extends "ashbah/base.html" %}{% block title %}ورود مدیریت | اشباح{% endblock %}
{% block content %}<section class="auth"><div class="auth-info"><small>CONTROL ROOM / 01</small><h1>اتاق فرمان<br><span>اشباح</span></h1><p>اعضا، مأموریت‌ها و روند انجام فعالیت‌ها را مدیریت کن.</p></div><div class="panel"><small>MANAGER ACCESS</small><h2>ورود مدیر</h2><p class="muted">اطلاعات حساب مدیریت را وارد کنید.</p><form method="post" class="form">{% csrf_token %}<label>نام کاربری<input name="username" autocomplete="username" required autofocus></label><label>رمز عبور<input type="password" name="password" autocomplete="current-password" required></label><button class="btn primary full">ورود به داشبورد</button></form><a class="back" href="{% url 'ashbah:home' %}">بازگشت به اشباح</a></div></section>{% endblock %}
''',
    "ashbah/templates/ashbah/member_login.html": r'''
{% extends "ashbah/base.html" %}{% block title %}ورود اعضا | اشباح{% endblock %}
{% block content %}<section class="auth"><div class="auth-info"><small>MEMBER AREA / 02</small><h1>مسیر تو،<br><span>از اینجا شروع می‌شود.</span></h1><p>وارد فضای شخصی خودت شو و مأموریت‌هایت را ببین.</p></div><div class="panel"><small>MEMBER ACCESS</small><h2>ورود عضو</h2><p class="muted">نام کاربری و رمزی را وارد کن که مدیر گروه در اختیارت گذاشته است.</p><form method="post" class="form">{% csrf_token %}<label>نام کاربری<input name="username" autocomplete="username" required autofocus></label><label>رمز عبور<input type="password" name="password" autocomplete="current-password" required></label><button class="btn primary full">ورود به پنل من</button></form><a class="back" href="{% url 'ashbah:home' %}">بازگشت به اشباح</a></div></section>{% endblock %}
''',
    "ashbah/templates/ashbah/manager_dashboard.html": r'''
{% extends "ashbah/base.html" %}{% block title %}مدیریت اشباح{% endblock %}
{% block content %}
<section class="heading"><div><small>MANAGEMENT OVERVIEW</small><h1>خوش برگشتی، <span>{{ manager.display_name }}</span></h1><p>وضعیت اعضا و مأموریت‌های گروه را از اینجا دنبال کن.</p></div><a class="btn primary" href="{% url 'ashbah:task_create' %}">+ تعریف تسک</a></section>
<section class="stats"><article><small>اعضای کل</small><b>{{ member_count }}</b></article><article><small>اعضای فعال</small><b>{{ active_member_count }}</b></article><article><small>کل تسک‌ها</small><b>{{ task_count }}</b></article><article><small>در انتظار بررسی</small><b>{{ submitted_count }}</b></article></section>
<section class="panel wide"><div class="panel-head"><div><small>MEMBERS</small><h2>اعضای گروه</h2></div><a class="btn ghost small" href="{% url 'ashbah:member_create' %}">+ افزودن عضو</a></div>
{% for member in members %}<div class="row"><div class="avatar">{{ member.full_name|slice:":1" }}</div><div class="grow"><b>{{ member.full_name }}</b><small>@{{ member.username }} · {{ member.tasks.count }} تسک</small></div><span class="pill {% if member.is_active %}ok{% endif %}">{% if member.is_active %}فعال{% else %}غیرفعال{% endif %}</span><form method="post" action="{% url 'ashbah:member_toggle' member.id %}">{% csrf_token %}<button class="linkbtn">{% if member.is_active %}غیرفعال‌سازی{% else %}فعال‌سازی{% endif %}</button></form></div>{% empty %}<div class="empty"><h3>هنوز عضوی اضافه نشده</h3><p>اولین حساب گروه را بساز.</p><a class="btn primary" href="{% url 'ashbah:member_create' %}">ساخت اولین عضو</a></div>{% endfor %}</section>
<section class="panel wide"><div class="panel-head"><div><small>LATEST MISSIONS</small><h2>آخرین تسک‌ها</h2></div><a class="linkbtn" href="{% url 'ashbah:task_create' %}">تسک جدید ←</a></div>
{% for task in tasks %}<a class="row taskrow" href="{% url 'ashbah:manager_task_detail' task.id %}"><div class="taskicon">{% if task.task_type == 'checklist' %}☑{% else %}✎{% endif %}</div><div class="grow"><b>{{ task.title }}</b><small>{{ task.member.full_name }} · {% if task.due_date %}مهلت {{ task.due_date|date:"Y/m/d" }}{% else %}بدون مهلت{% endif %}</small></div><span class="pill">{{ task.submission.get_status_display }}</span>←</a>{% empty %}<div class="empty">هنوز تسکی تعریف نشده است.</div>{% endfor %}</section>
{% endblock %}
''',
    "ashbah/templates/ashbah/member_create.html": r'''
{% extends "ashbah/base.html" %}{% block title %}افزودن عضو | اشباح{% endblock %}
{% block content %}<section class="formpage"><a class="back" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a><div class="panel wide"><small>NEW MEMBER</small><h1>ساخت حساب عضو</h1><p class="muted">ثبت‌نام عمومی وجود ندارد؛ حساب‌ها فقط توسط مدیر ساخته می‌شوند.</p><form method="post" class="form">{% csrf_token %}{% for field in form %}<label>{{ field.label }}{{ field }}{% for error in field.errors %}<em>{{ error }}</em>{% endfor %}</label>{% endfor %}<div class="notice">رمز اولیه هش‌شده ذخیره می‌شود و عضو در اولین ورود باید آن را تغییر دهد.</div><button class="btn primary full">ساخت حساب عضو</button></form></div></section>{% endblock %}
''',
    "ashbah/templates/ashbah/task_form.html": r'''
{% extends "ashbah/base.html" %}{% block title %}تعریف تسک | اشباح{% endblock %}
{% block content %}<section class="formpage"><a class="back" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a><div class="panel wide"><small>NEW MISSION</small><h1>تعریف مأموریت جدید</h1><p class="muted">عضو و نوع پاسخ را مشخص کن.</p><form method="post" class="form">{% csrf_token %}{% for field in form %}<label>{{ field.label }}{{ field }}{% if field.help_text %}<small class="help">{{ field.help_text }}</small>{% endif %}{% for error in field.errors %}<em>{{ error }}</em>{% endfor %}</label>{% endfor %}<div class="notice">تسک تیک‌دار با تکمیل همه موارد ارسال می‌شود. در تسک متنی عضو پاسخ خود را می‌نویسد.</div><button class="btn primary full">ثبت و ارسال تسک</button></form></div></section>{% endblock %}
''',
    "ashbah/templates/ashbah/member_dashboard.html": r'''
{% extends "ashbah/base.html" %}{% block title %}پنل من | اشباح{% endblock %}
{% block content %}<section class="heading"><div><small>YOUR PRIVATE SPACE</small><h1>سلام، <span>{{ member.full_name }}</span></h1><p>فعالیت‌ها و مأموریت‌هایت را از اینجا دنبال کن.</p></div><code>@{{ member.username }}</code></section>
<section class="stats three"><article><small>همه تسک‌ها</small><b>{{ total_tasks }}</b></article><article><small>نیازمند پیگیری</small><b>{{ pending_tasks }}</b></article><article><small>تأییدشده</small><b>{{ completed_tasks }}</b></article></section>
<section class="panel wide"><div class="panel-head"><div><small>YOUR MISSIONS</small><h2>فهرست مأموریت‌ها</h2></div></div>{% for task in tasks %}<a class="row taskrow" href="{% url 'ashbah:member_task_detail' task.id %}"><div class="taskicon">{% if task.task_type == 'checklist' %}☑{% else %}✎{% endif %}</div><div class="grow"><b>{{ task.title }}</b><small>{% if task.task_type == 'checklist' %}تسک تیک‌دار{% else %}تسک متنی{% endif %} · {% if task.due_date %}مهلت {{ task.due_date|date:"Y/m/d" }}{% else %}بدون مهلت{% endif %}</small></div><span class="pill">{{ task.submission.get_status_display }}</span>←</a>{% empty %}<div class="empty"><h3>فعلاً مأموریتی نداری</h3><p>وقتی مدیر برایت تسکی تعریف کند، اینجا نمایش داده می‌شود.</p></div>{% endfor %}</section>{% endblock %}
''',
    "ashbah/templates/ashbah/member_task_detail.html": r'''
{% extends "ashbah/base.html" %}{% block title %}{{ task.title }} | اشباح{% endblock %}
{% block content %}<section class="formpage"><a class="back" href="{% url 'ashbah:member_dashboard' %}">← بازگشت به مأموریت‌ها</a><div class="panel wide"><small>{% if task.task_type == 'checklist' %}CHECKLIST MISSION{% else %}WRITTEN MISSION{% endif %}</small><h1>{{ task.title }}</h1>{% if task.description %}<p class="description">{{ task.description|linebreaksbr }}</p>{% endif %}<div class="meta"><span class="pill">{{ submission.get_status_display }}</span>{% if task.due_date %}<span>مهلت: {{ task.due_date|date:"Y/m/d" }}</span>{% endif %}</div>{% if submission.review_note %}<div class="notice"><b>یادداشت مدیر:</b><br>{{ submission.review_note|linebreaksbr }}</div>{% endif %}
{% if task.task_type == 'checklist' %}<form method="post" class="form">{% csrf_token %}<div class="checks">{% for item in task.items.all %}<label class="check"><input type="checkbox" name="checked_items" value="{{ item.id }}" {% if item.id in completed_ids %}checked{% endif %} {% if is_locked %}disabled{% endif %}><span>{{ item.title }}</span></label>{% endfor %}</div>{% if is_locked %}<div class="notice">این تسک ارسال شده و تا زمان بررسی مدیر قابل تغییر نیست.</div>{% else %}<button class="btn primary full">ذخیره پیشرفت / ارسال در صورت تکمیل</button>{% endif %}</form>
{% else %}<form method="post" class="form">{% csrf_token %}<label>پاسخ تو<textarea name="written_answer" rows="9" placeholder="اینجا پاسخ خودت را بنویس..." {% if is_locked %}readonly{% endif %}>{{ submission.written_answer }}</textarea></label>{% if is_locked %}<div class="notice">پاسخ ارسال شده و منتظر بررسی مدیر است.</div>{% else %}<button class="btn primary full">ارسال پاسخ برای بررسی</button>{% endif %}</form>{% endif %}</div></section>{% endblock %}
''',
    "ashbah/templates/ashbah/manager_task_detail.html": r'''
{% extends "ashbah/base.html" %}{% block title %}بررسی تسک | اشباح{% endblock %}
{% block content %}<section class="formpage"><a class="back" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a><div class="panel wide"><small>MISSION REVIEW</small><h1>{{ task.title }}</h1><p class="muted">عضو: {{ task.member.full_name }} · @{{ task.member.username }}</p>{% if task.description %}<p class="description">{{ task.description|linebreaksbr }}</p>{% endif %}<div class="meta"><span class="pill">{{ submission.get_status_display }}</span></div>
{% if task.task_type == 'checklist' %}<div class="checks">{% for item in task.items.all %}<div class="check {% if item.id in completed_ids %}checked{% endif %}"><span>{{ item.title }}</span><small>{% if item.id in completed_ids %}انجام شده{% else %}انجام نشده{% endif %}</small></div>{% endfor %}</div>{% else %}<div class="answer">{{ submission.written_answer|default:"هنوز پاسخی ارسال نشده است."|linebreaksbr }}</div>{% endif %}
{% if submission.review_note %}<div class="notice"><b>یادداشت قبلی:</b><br>{{ submission.review_note|linebreaksbr }}</div>{% endif %}
{% if submission.status == 'submitted' %}<form method="post" class="form">{% csrf_token %}<label>یادداشت برای عضو (اختیاری)<textarea name="review_note" rows="4" placeholder="بازخورد مدیر..."></textarea></label><div class="actions"><button class="btn primary" name="action" value="approve">تأیید تسک</button><button class="btn danger" name="action" value="revision">درخواست اصلاح</button></div></form>{% else %}<div class="notice">برای بررسی نهایی، عضو باید ابتدا تسک را ارسال کند.</div>{% endif %}</div></section>{% endblock %}
''',
    "ashbah/templates/ashbah/password_change.html": r'''
{% extends "ashbah/base.html" %}{% block title %}تغییر رمز | اشباح{% endblock %}
{% block content %}<section class="formpage"><div class="panel"><small>ACCOUNT SECURITY</small><h1>یک رمز شخصی انتخاب کن</h1><p class="muted">برای امنیت حساب، رمز اولیه را تغییر بده.</p><form method="post" class="form">{% csrf_token %}{% for field in form %}<label>{{ field.label }}{{ field }}{% for error in field.errors %}<em>{{ error }}</em>{% endfor %}</label>{% endfor %}<button class="btn primary full">ذخیره رمز جدید</button></form></div></section>{% endblock %}
''',
    "ashbah/static/ashbah/css/ashbah.css": r'''
:root{color-scheme:dark;--bg:#0b0b12;--panel:#14131f;--line:rgba(255,255,255,.09);--text:#f2eff9;--muted:#9a96aa;--purple:#a78bfa;--green:#6ee7b7;--red:#fb7185;font-family:Tahoma,"Segoe UI",sans-serif}*{box-sizing:border-box}body{margin:0;min-height:100vh;color:var(--text);background:radial-gradient(ellipse at 80% 0,rgba(116,73,204,.16),transparent 35rem),var(--bg);font-family:Tahoma,"Segoe UI",sans-serif}a{color:inherit;text-decoration:none}button,input,textarea,select{font:inherit}.shell{width:min(1160px,calc(100% - 32px));margin:auto}.topbar{min-height:82px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line)}.brand{display:flex;align-items:center;gap:11px}.brand-mark,.hero-mark{display:grid;place-items:center;background:linear-gradient(145deg,#a78bfa,#6840cf);font-weight:bold;box-shadow:0 8px 28px #855cf633}.brand-mark{width:42px;height:42px;border-radius:14px;font-size:23px}.brand b,.brand small{display:block}.brand small{color:var(--muted);font-size:10px;margin-top:4px}.topbar nav{display:flex;align-items:center;gap:20px;font-size:12px;color:#d4cfe0}.topbar nav form{margin:0}.logout,.linkbtn{border:0;background:none;color:var(--purple);cursor:pointer;font-size:11px}.topbar nav a:hover,.back:hover{color:var(--purple)}main{min-height:calc(100vh - 160px);padding:35px 0 65px}footer{display:flex;justify-content:space-between;border-top:1px solid var(--line);padding:22px 0;color:#7e798e;font-size:11px}footer small{letter-spacing:2px}.hero{text-align:center;padding:68px 15px 48px}.hero-mark{width:78px;height:78px;border-radius:25px;margin:25px auto 18px;font-size:40px}.eyebrow,.hero small,.auth-info small,.panel>small,.panel-head small,.heading>div>small{color:#b6a4ed;font-size:10px;letter-spacing:1.6px}.hero h1{font-size:clamp(30px,5vw,52px);margin:0}.hero h1 span,.heading h1 span,.auth-info h1 span{color:var(--purple)}.hero p{max-width:570px;margin:14px auto 25px;color:var(--muted);line-height:2;font-size:13px}.actions{display:flex;justify-content:center;gap:11px;flex-wrap:wrap}.btn{display:inline-flex;align-items:center;justify-content:center;border:1px solid transparent;border-radius:12px;padding:12px 18px;color:white;font-size:12px;font-weight:bold;cursor:pointer;transition:.2s}.btn:hover{transform:translateY(-2px);filter:brightness(1.08)}.primary{background:linear-gradient(115deg,#986df4,#7045d5);box-shadow:0 8px 24px #8054dd30}.ghost{border-color:var(--line);background:#ffffff08;color:#ddd8e9}.danger{background:#fb71851b;border-color:#fb718544;color:#fda4af}.full{width:100%}.hint{display:block;margin-top:20px;color:#777386;font-size:10px}.features{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:12px 0 30px}.features article,.panel,.stats article{background:linear-gradient(145deg,#191826,#11111b);border:1px solid var(--line);border-radius:18px}.features article{padding:21px}.features article small{color:var(--purple)}.features h3{margin:13px 0 7px;font-size:15px}.features p{margin:0;color:var(--muted);font-size:11px;line-height:2}.auth{max-width:940px;min-height:550px;margin:auto;display:grid;grid-template-columns:1fr minmax(320px,420px);gap:48px;align-items:center}.auth-info h1{font-size:42px;line-height:1.6}.auth-info p,.muted{color:var(--muted);font-size:12px;line-height:2}.panel{padding:27px}.panel h1,.panel h2{margin:10px 0 6px}.form{display:grid;gap:16px;margin-top:21px}.form label{display:grid;gap:8px;font-size:12px;color:#ddd8e9}input,textarea,select{width:100%;padding:12px;border:1px solid #ffffff20;border-radius:10px;background:#0d0d16;color:var(--text);outline:none}input:focus,textarea:focus,select:focus{border-color:#a78bfa99}textarea{resize:vertical;line-height:1.9}.back{display:inline-block;margin-bottom:15px;color:var(--muted);font-size:11px}.formpage{max-width:780px;margin:auto}.wide{margin-top:16px}.form em{color:#fda4af;font-size:10px;font-style:normal}.help{font-size:10px;color:var(--muted)}.notice{padding:12px 14px;border:1px solid #a78bfa30;border-radius:11px;background:#8b5cf611;color:#c8bee4;font-size:11px;line-height:2}.heading{display:flex;align-items:center;justify-content:space-between;gap:15px;margin-bottom:24px}.heading h1{font-size:30px;margin:9px 0 4px}.heading p{color:var(--muted);font-size:11px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:19px}.stats.three{grid-template-columns:repeat(3,1fr)}.stats article{padding:17px}.stats small,.stats b{display:block}.stats small{color:var(--muted);font-size:10px}.stats b{font-size:28px;margin-top:7px}.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:14px}.panel-head h2{font-size:18px;margin:5px 0}.small{padding:9px 12px;font-size:10px}.row{display:flex;align-items:center;gap:12px;padding:13px 0;border-top:1px solid var(--line)}.avatar,.taskicon{display:grid;place-items:center;width:38px;height:38px;flex:0 0 38px;border-radius:12px;background:#a78bfa1b;color:#c7b5ff}.grow{display:grid;gap:4px;flex:1;min-width:0}.grow b{font-size:11px}.grow small{color:var(--muted);font-size:10px}.pill{white-space:nowrap;padding:5px 9px;border-radius:30px;background:#ffffff0d;color:#bbb5c9;font-size:10px}.pill.ok{background:#6ee7b717;color:var(--green)}.taskrow:hover{background:#ffffff05}.taskrow .pill{margin-inline-start:auto}.empty{text-align:center;padding:28px 10px;color:var(--muted);font-size:11px}.empty h3{color:var(--text)}.description{color:#c6c0d0;font-size:12px;line-height:2}.meta{display:flex;gap:12px;align-items:center;margin:15px 0;color:var(--muted);font-size:10px}.checks{display:grid;gap:9px;margin:14px 0}.check{display:flex;align-items:center;gap:10px;border:1px solid var(--line);border-radius:11px;padding:13px;background:#ffffff05;font-size:12px}.check input{width:18px;height:18px;accent-color:#9064ed}.check small{margin-right:auto;color:var(--muted);font-size:10px}.check.checked{color:var(--green)}.answer{padding:17px;border:1px solid var(--line);border-radius:12px;background:#ffffff05;line-height:2;font-size:12px}.messages{display:grid;gap:8px;margin-bottom:15px}.message{padding:11px;border:1px solid var(--line);border-radius:10px;background:var(--panel);font-size:11px}.message.success{color:var(--green)}.message.error{color:#fda4af}.message.warning{color:#fbbf24}@media(max-width:760px){.auth{grid-template-columns:1fr;gap:10px}.auth-info h1{font-size:32px}.auth-info{padding:15px 0}.features{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}.heading{align-items:flex-start;flex-direction:column}.panel{padding:19px}.row{gap:8px}.pill{font-size:9px;padding:4px 7px}}@media(max-width:430px){.shell{width:calc(100% - 22px)}.topbar{min-height:70px}.topbar nav{gap:11px;font-size:10px}main{padding-top:23px}.stats article{padding:13px}.stats b{font-size:23px}footer{font-size:9px}}
''',
}


def write_file(relative_path, content):
    path = ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(content).lstrip("\n"), encoding="utf-8")


def patch_once(path, old, new, description):
    original = path.read_text(encoding="utf-8-sig")
    if new.strip() in original:
        return
    if old not in original:
        raise SystemExit(f"توقف: محل مناسب برای تغییر {description} در {path} پیدا نشد؛ این فایل را دستی تغییر ندادم.")
    path.write_text(original.replace(old, new, 1), encoding="utf-8")


settings_path = ROOT / "config" / "settings.py"
urls_path = ROOT / "config" / "urls.py"
if not settings_path.exists() or not urls_path.exists():
    raise SystemExit("این اسکریپت باید در ریشه پروژه رویش و کنار manage.py اجرا شود.")

for relative_path, content in FILES.items():
    write_file(relative_path, content)

patch_once(
    settings_path,
    '    "finance",\n]',
    '    "finance",\n    "ashbah.apps.AshbahConfig",\n]',
    "ثبت اپ اشباح در INSTALLED_APPS",
)
patch_once(
    urls_path,
    '    path("forms/", include("formbuilder.urls")),\n]',
    '    path("forms/", include("formbuilder.urls")),\n    path("ashbah/", include("ashbah.urls")),\n]',
    "ثبت مسیر اشباح در config/urls.py",
)

print("اپ اشباح و فایل‌های اولیه ساخته شدند.")
print("گام بعدی:")
print("  python manage.py makemigrations ashbah")
print("  python manage.py migrate")
print('  python manage.py create_ashbah_manager --username nima --name "آقا نیما"')
print("  python manage.py runserver")
print("آدرس محلی: http://127.0.0.1:8000/ashbah/")
