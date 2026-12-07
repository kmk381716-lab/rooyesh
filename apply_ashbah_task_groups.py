from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent


def read_required(relative_path: str) -> str:
    path = ROOT / relative_path
    if not path.exists():
        raise SystemExit(f"فایل پیدا نشد: {relative_path}\nاسکریپت را کنار manage.py اجرا کن.")
    return path.read_text(encoding="utf-8")


def write_backup(relative_path: str, content: str) -> None:
    path = ROOT / relative_path
    backup = path.with_suffix(path.suffix + ".before_task_groups.bak")
    if not backup.exists():
        backup.write_text(content, encoding="utf-8")


def replace_function(source: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    start = source.find(start_marker)
    if start < 0:
        raise SystemExit(f"نقطه شروع تابع {label} پیدا نشد؛ هیچ تغییری در این فایل ذخیره نشد.")
    end = source.find(end_marker, start + len(start_marker))
    if end < 0:
        raise SystemExit(f"نقطه پایان تابع {label} پیدا نشد؛ هیچ تغییری در این فایل ذخیره نشد.")
    return source[:start] + replacement.rstrip() + "\n\n" + source[end:]


def ensure_import(source: str, import_line: str, anchor: str) -> str:
    if import_line in source:
        return source
    if anchor not in source:
        raise SystemExit(f"محل افزودن import پیدا نشد: {anchor}")
    return source.replace(anchor, anchor + import_line + "\n", 1)


def patch_views() -> None:
    relative = "ashbah/views.py"
    source = read_required(relative)
    original = source

    source = ensure_import(
        source,
        "from home.utils.jalali import format_jalali_date",
        "from django.views.decorators.http import require_POST, require_http_methods\n",
    )

    helper = r'''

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
'''
    if "def _group_tasks_by_day(" not in source:
        source = source.replace("\nMANAGER_SESSION_KEY =", helper + "\n\nMANAGER_SESSION_KEY =", 1)

    manager_func = r'''@manager_required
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
'''
    source = replace_function(
        source,
        "@manager_required\ndef manager_dashboard(request):",
        "@manager_required\n@require_http_methods([\"GET\", \"POST\"])\ndef member_create",
        manager_func,
        "manager_dashboard",
    )

    member_func = r'''@member_required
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
'''
    source = replace_function(
        source,
        "@member_required\ndef member_dashboard(request):",
        "@member_required\n@require_http_methods([\"GET\", \"POST\"])\ndef member_task_detail",
        member_func,
        "member_dashboard",
    )

    # Add Jalali date strings to both detail views without changing submission logic.
    old_manager_render = '''    return render(request, "ashbah/manager_task_detail.html", {
        "task": task, "submission": submission, "completed_ids": completed_ids,
    })'''
    new_manager_render = '''    return render(request, "ashbah/manager_task_detail.html", {
        "task": task,
        "submission": submission,
        "completed_ids": completed_ids,
        "due_date_jalali": format_jalali_date(task.due_date),
        "submitted_at_jalali": format_jalali_date(submission.submitted_at),
    })'''
    if old_manager_render in source:
        source = source.replace(old_manager_render, new_manager_render, 1)
    elif '"submitted_at_jalali": format_jalali_date(submission.submitted_at)' not in source:
        raise SystemExit("ساختار خروجی صفحه بررسی تسک‌ها متفاوت است؛ این بخش را دستی بررسی کن.")

    old_member_render = '''    return render(request, "ashbah/member_task_detail.html", {
        "member": request.ashbah_member, "task": task, "submission": submission,
        "completed_ids": completed_ids, "is_locked": locked,
    })'''
    new_member_render = '''    return render(request, "ashbah/member_task_detail.html", {
        "member": request.ashbah_member,
        "task": task,
        "submission": submission,
        "completed_ids": completed_ids,
        "is_locked": locked,
        "due_date_jalali": format_jalali_date(task.due_date),
        "submitted_at_jalali": format_jalali_date(submission.submitted_at),
    })'''
    if old_member_render in source:
        source = source.replace(old_member_render, new_member_render, 1)
    elif '"submitted_at_jalali": format_jalali_date(submission.submitted_at)' not in source:
        raise SystemExit("ساختار خروجی صفحه جزئیات تسک عضو متفاوت است؛ این بخش را دستی بررسی کن.")

    if source != original:
        write_backup(relative, original)
        (ROOT / relative).write_text(source, encoding="utf-8")


def patch_forms() -> None:
    relative = "ashbah/forms.py"
    source = read_required(relative)
    original = source

    source = ensure_import(
        source,
        "from home.utils.jalali import parse_jalali_date",
        "from django.core.exceptions import ValidationError\n",
    )

    if "due_date = forms.CharField(" not in source:
        anchor = "class TaskCreateForm(forms.ModelForm):\n"
        declaration = '''class TaskCreateForm(forms.ModelForm):
    due_date = forms.CharField(
        label="مهلت انجام (تاریخ شمسی)",
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "مثلاً ۱۴۰۵/۰۹/۱۶",
            "inputmode": "numeric",
            "autocomplete": "off",
        }),
    )
'''
        if anchor not in source:
            raise SystemExit("کلاس TaskCreateForm در ashbah/forms.py پیدا نشد.")
        source = source.replace(anchor, declaration, 1)

    # Replace the old HTML date widget (if present) so it no longer prompts for Gregorian dates.
    source = source.replace(
        '"due_date": forms.DateInput(attrs={"type": "date"}),',
        '"due_date": forms.TextInput(attrs={"placeholder": "مثلاً ۱۴۰۵/۰۹/۱۶", "inputmode": "numeric"}),',
    )

    clean_anchor = "    def clean_checklist_items(self):\n"
    clean_method = '''    def clean_due_date(self):
        raw_value = (self.cleaned_data.get("due_date") or "").strip()
        if not raw_value:
            return None
        try:
            return parse_jalali_date(raw_value)
        except ValidationError as exc:
            raise ValidationError(exc.messages)

'''
    if "def clean_due_date(self):" not in source:
        if clean_anchor not in source:
            raise SystemExit("محل افزودن clean_due_date پیدا نشد.")
        source = source.replace(clean_anchor, clean_method + clean_anchor, 1)

    if source != original:
        write_backup(relative, original)
        (ROOT / relative).write_text(source, encoding="utf-8")


def patch_templates() -> None:
    member_template = r'''{% extends "ashbah/base.html" %}
{% block title %}پنل من | اشباح{% endblock %}
{% block content %}
<section class="dashboard-heading reveal">
    <div><span class="section-kicker">YOUR PRIVATE SPACE</span><h1>سلام {{ member.full_name }}! <span class="wave">👋</span></h1><p>مأموریت‌هات اینجان؛ یکی‌یکی انجامشون بده و جلو برو.</p></div>
    <span class="username-chip">@{{ member.username }}</span>
</section>
<section class="stats-grid stats-three">
    <article class="stat-card reveal"><span class="stat-icon stat-violet">📚</span><small>همه مأموریت‌ها</small><strong>{{ total_tasks }}</strong><em>تعداد کل تسک‌ها</em></article>
    <article class="stat-card reveal"><span class="stat-icon stat-orange">⏳</span><small>انجام‌نشده / نیازمند پیگیری</small><strong>{{ pending_tasks }}</strong><em>هنوز باید انجامشون بدی</em></article>
    <article class="stat-card reveal"><span class="stat-icon stat-green">📨</span><small>ارسال‌شده یا تأییدشده</small><strong>{{ sent_tasks_count }}</strong><em>تحویل مربی شده‌اند</em></article>
</section>

<section class="content-card reveal task-group-section">
    <div class="content-card-head"><div><span class="section-kicker">TO DO / KEEP MOVING</span><h2>مأموریت‌های انجام‌نشده <span class="heading-count">{{ pending_tasks }}</span></h2></div><span class="heading-hint">هنوز وقتشه! 💪</span></div>
    {% for group in unfinished_task_groups %}
        <div class="task-date-group"><div class="task-date-heading"><span class="date-icon">📅</span><b>{{ group.date_label }}</b><small>{{ group.count }} مأموریت</small></div>
            <div class="task-list">
            {% for task in group.tasks %}
                <a class="task-row" href="{% url 'ashbah:member_task_detail' task.id %}"><span class="task-type-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><span class="task-main"><b>{{ task.title }}</b><small>{% if task.task_type == 'checklist' %}چک‌لیستی{% else %}پاسخ متنی{% endif %}{% if task.due_date %} <i>·</i> مهلت {{ task.due_date|date:"Y/m/d" }}{% endif %}</small></span><span class="status-pill task-status">{{ task.submission.get_status_display }}</span><span class="row-arrow">←</span></a>
            {% endfor %}
            </div>
        </div>
    {% empty %}
        <div class="empty-state"><span class="empty-emoji">🛸</span><h3>هیچ مأموریت عقب‌افتاده‌ای نداری!</h3><p>فعلاً همه‌چیز رو به راهه؛ روح کوچولوی اشباح بهت افتخار می‌کنه 😎</p></div>
    {% endfor %}
</section>

<section class="content-card reveal task-group-section sent-section">
    <div class="content-card-head"><div><span class="section-kicker">SENT / COMPLETED</span><h2>ارسال‌شده برای مربی <span class="heading-count">{{ sent_tasks_count }}</span></h2></div><span class="heading-hint">تحویل دادی؛ آفرین! 🚀</span></div>
    {% for group in sent_task_groups %}
        <div class="task-date-group"><div class="task-date-heading"><span class="date-icon">📨</span><b>{{ group.date_label }}</b><small>{{ group.count }} مأموریت</small></div>
            <div class="task-list">
            {% for task in group.tasks %}
                <a class="task-row" href="{% url 'ashbah:member_task_detail' task.id %}"><span class="task-type-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><span class="task-main"><b>{{ task.title }}</b><small>{% if task.task_type == 'checklist' %}چک‌لیستی{% else %}پاسخ متنی{% endif %}</small></span><span class="status-pill task-status {% if task.submission.status == 'approved' %}status-approved{% else %}status-submitted{% endif %}">{{ task.submission.get_status_display }}</span><span class="row-arrow">←</span></a>
            {% endfor %}
            </div>
        </div>
    {% empty %}
        <div class="empty-state"><span class="empty-emoji">📭</span><h3>هنوز چیزی ارسال نکردی</h3><p>وقتی مأموریتی رو تحویل بدی، اینجا با تاریخ ارسالش ثبت می‌شه.</p></div>
    {% endfor %}
</section>
{% endblock %}
'''

    manager_template = r'''{% extends "ashbah/base.html" %}
{% block title %}داشبورد مدیریت | اشباح{% endblock %}
{% block content %}
<section class="dashboard-heading reveal"><div><span class="section-kicker">MANAGEMENT OVERVIEW</span><h1>خوش برگشتی، <span>{{ manager.display_name }}</span>! 👋</h1><p>اتاق فرمان آماده‌ست؛ ببین اعضا تو چه مرحله‌ای هستن.</p></div><a class="btn btn-primary btn-large" href="{% url 'ashbah:task_create' %}"><span>تعریف مأموریت جدید</span><b>＋</b></a></section>
<section class="stats-grid stats-four">
    <article class="stat-card reveal"><span class="stat-icon stat-violet">👥</span><small>اعضای کل</small><strong>{{ member_count }}</strong><em>همه اعضای ثبت‌شده</em></article>
    <article class="stat-card reveal"><span class="stat-icon stat-green">🟢</span><small>اعضای فعال</small><strong>{{ active_member_count }}</strong><em>حساب‌های فعال</em></article>
    <article class="stat-card reveal"><span class="stat-icon stat-blue">🎯</span><small>کل مأموریت‌ها</small><strong>{{ task_count }}</strong><em>تسک‌های تعریف‌شده</em></article>
    <article class="stat-card stat-highlight reveal"><span class="stat-icon stat-orange">📨</span><small>در انتظار بررسی</small><strong>{{ submitted_count }}</strong><em>منتظر نگاه تیزبین تو!</em></article>
</section>
<section class="content-card reveal"><div class="content-card-head"><div><span class="section-kicker">YOUR CREW</span><h2>اعضای گروه <span class="heading-count">{{ member_count }}</span></h2></div><a class="btn btn-soft btn-small" href="{% url 'ashbah:member_create' %}">＋ افزودن عضو</a></div>
    <div class="member-list">
    {% for member in members %}<div class="member-row"><div class="member-avatar">{{ member.full_name|slice:":1" }}</div><div class="member-main"><b>{{ member.full_name }}</b><small>@{{ member.username }} <i>·</i> {{ member.tasks.count }} مأموریت</small></div><span class="status-pill {% if member.is_active %}status-active{% else %}status-inactive{% endif %}">{% if member.is_active %}فعال{% else %}غیرفعال{% endif %}</span><form method="post" action="{% url 'ashbah:member_toggle' member.id %}">{% csrf_token %}<button class="text-action" type="submit">{% if member.is_active %}غیرفعال‌سازی{% else %}فعال‌سازی{% endif %}</button></form></div>
    {% empty %}<div class="empty-state"><span class="empty-emoji">🦇</span><h3>هنوز کسی به گروه اضافه نشده!</h3><p>اولین عضو رو اضافه کن تا ماجرا شروع بشه.</p><a class="btn btn-primary" href="{% url 'ashbah:member_create' %}">ساخت اولین عضو</a></div>{% endfor %}
    </div>
</section>

<section class="content-card reveal task-group-section manager-task-section"><div class="content-card-head"><div><span class="section-kicker">WAITING FOR REVIEW</span><h2>ارسال‌شده و در انتظار بررسی <span class="heading-count">{{ submitted_count }}</span></h2></div><span class="heading-hint">نوبت بررسی توئه 🧐</span></div>
{% for group in waiting_for_manager_groups %}<div class="task-date-group"><div class="task-date-heading"><span class="date-icon">📨</span><b>{{ group.date_label }}</b><small>{{ group.count }} مورد ارسال‌شده</small></div><div class="task-list">{% for task in group.tasks %}<a class="task-row" href="{% url 'ashbah:manager_task_detail' task.id %}"><span class="task-type-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><span class="task-main"><b>{{ task.title }}</b><small>{{ task.member.full_name }} <i>·</i> {% if task.submission.submitted_at %}ارسال عضو{% else %}ثبت نشده{% endif %}</small></span><span class="status-pill status-submitted">در انتظار بررسی</span><span class="row-arrow">←</span></a>{% endfor %}</div></div>{% empty %}<div class="empty-inline">فعلاً مأموریتی برای بررسی نداریم. می‌تونی یه چای بخوری ☕</div>{% endfor %}
</section>

<section class="content-card reveal task-group-section"><div class="content-card-head"><div><span class="section-kicker">MEMBER PROGRESS</span><h2>هنوز انجام‌نشده / نیازمند پیگیری</h2></div><span class="heading-hint">یادآوری دوستانه لازم؟ 👀</span></div>
{% for group in waiting_for_member_groups %}<div class="task-date-group"><div class="task-date-heading"><span class="date-icon">🗓️</span><b>{{ group.date_label }}</b><small>{{ group.count }} مأموریت</small></div><div class="task-list">{% for task in group.tasks %}<a class="task-row" href="{% url 'ashbah:manager_task_detail' task.id %}"><span class="task-type-icon">{% if task.task_type == 'checklist' %}☑{% else %}✍️{% endif %}</span><span class="task-main"><b>{{ task.title }}</b><small>{{ task.member.full_name }} · {% if task.due_date %}مهلت {{ task.due_date_jalali }}{% else %}بدون مهلت{% endif %}</small></span><span class="status-pill task-status">{{ task.submission.get_status_display }}</span><span class="row-arrow">←</span></a>{% endfor %}</div></div>{% empty %}<div class="empty-inline">همه اعضا کارهاشون رو ارسال کرده‌اند؛ عالیه! 🎉</div>{% endfor %}
</section>

<section class="content-card reveal task-group-section"><div class="content-card-head"><div><span class="section-kicker">APPROVED</span><h2>مأموریت‌های تأییدشده</h2></div><span class="heading-hint">این‌ها رفتن توی تالار افتخارات 🏆</span></div>
{% for group in approved_task_groups %}<div class="task-date-group"><div class="task-date-heading"><span class="date-icon">🏆</span><b>{{ group.date_label }}</b><small>{{ group.count }} مأموریت</small></div><div class="task-list">{% for task in group.tasks %}<a class="task-row" href="{% url 'ashbah:manager_task_detail' task.id %}"><span class="task-type-icon">🏆</span><span class="task-main"><b>{{ task.title }}</b><small>{{ task.member.full_name }}</small></span><span class="status-pill status-approved">تأییدشده</span><span class="row-arrow">←</span></a>{% endfor %}</div></div>{% empty %}<div class="empty-inline">هنوز مأموریت تأییدشده‌ای نداریم.</div>{% endfor %}
</section>
{% endblock %}
'''

    replacements = {
        "ashbah/templates/ashbah/member_dashboard.html": member_template,
        "ashbah/templates/ashbah/manager_dashboard.html": manager_template,
    }
    for relative, new_content in replacements.items():
        old = read_required(relative)
        if old.strip() != new_content.strip():
            write_backup(relative, old)
            (ROOT / relative).write_text(new_content, encoding="utf-8")

    for relative in [
        "ashbah/templates/ashbah/member_task_detail.html",
        "ashbah/templates/ashbah/manager_task_detail.html",
    ]:
        old = read_required(relative)
        new = old.replace(
            "{{ task.due_date|date:\"Y/m/d\" }}",
            "{{ due_date_jalali }}",
        )
        new = new.replace(
            "{{ task.due_date|date:\"Y/m/d\" }}",
            "{{ due_date_jalali }}",
        )
        if "task.due_date|date:" in new and "due_date_jalali" not in new:
            raise SystemExit(f"قالب {relative} الگوی تاریخ قابل تشخیص ندارد.")
        if new != old:
            write_backup(relative, old)
            (ROOT / relative).write_text(new, encoding="utf-8")

    # Jalali date guidance and field placeholder on the task creation page.
    relative = "ashbah/templates/ashbah/task_form.html"
    old = read_required(relative)
    new = old.replace(
        "عضو و نوع پاسخ را مشخص کن.",
        "عضو، نوع پاسخ و مهلت شمسی مأموریت را مشخص کن.",
    )
    new = new.replace(
        "<div class=\"notice\">تسک تیک‌دار با تکمیل همه موارد ارسال می‌شود. در تسک متنی عضو پاسخ خود را می‌نویسد.</div>",
        "<div class=\"notice\">تاریخ مهلت را شمسی وارد کن؛ مثلاً ۱۴۰۵/۰۹/۱۶. تسک تیک‌دار با تکمیل موارد برای بررسی ارسال می‌شود و در تسک متنی عضو پاسخ خودش را می‌نویسد.</div>",
    )
    if new != old:
        write_backup(relative, old)
        (ROOT / relative).write_text(new, encoding="utf-8")


def patch_css() -> None:
    relative = "ashbah/static/ashbah/css/ashbah.css"
    source = read_required(relative)
    marker = "/* ASHBAH TASK DAY GROUPS */"
    if marker in source:
        return
    extra = r'''

/* ASHBAH TASK DAY GROUPS */
.task-group-section { margin-top: 24px; }
.task-group-section + .task-group-section { margin-top: 22px; }
.task-date-group { margin-top: 16px; }
.task-date-heading {
    display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
    min-height: 46px; padding: 10px 14px; margin-bottom: 5px;
    border: 1px solid var(--border, rgba(160,140,210,.18));
    border-radius: 14px; background: var(--surface-soft, rgba(130,105,185,.07));
}
.task-date-heading b { font-size: 13px; }
.task-date-heading small { margin-inline-start: auto; color: var(--muted, #9290a3); font-size: 10px; }
.task-date-heading .date-icon { font-size: 16px; }
.task-date-group .task-row { border-radius: 13px; padding-inline: 12px; }
.sent-section .task-date-heading { border-color: rgba(57,190,145,.2); }
.manager-task-section .task-date-heading { border-color: rgba(148,115,235,.25); }
.status-submitted { color: #579de8; background: rgba(87,157,232,.12); }
.status-approved { color: #17a777; background: rgba(23,167,119,.12); }
.heading-count { display: inline-flex; min-width: 26px; height: 26px; align-items: center; justify-content: center; margin-inline-start: 5px; border-radius: 9px; font-size: 11px; vertical-align: middle; }
@media (max-width: 640px) {
    .task-date-heading { gap: 7px; padding: 9px 11px; }
    .task-date-heading b { font-size: 11px; }
    .task-date-heading small { width: 100%; margin-inline-start: 31px; }
    .task-date-group .task-row { align-items: flex-start; }
    .task-date-group .task-status { white-space: normal; }
}
'''
    write_backup(relative, source)
    (ROOT / relative).write_text(source.rstrip() + "\n" + extra, encoding="utf-8")


def main() -> None:
    required = [
        "ashbah/views.py",
        "ashbah/forms.py",
        "ashbah/templates/ashbah/member_dashboard.html",
        "ashbah/templates/ashbah/manager_dashboard.html",
        "ashbah/templates/ashbah/member_task_detail.html",
        "ashbah/templates/ashbah/manager_task_detail.html",
        "ashbah/templates/ashbah/task_form.html",
        "ashbah/static/ashbah/css/ashbah.css",
        "home/utils/jalali.py",
    ]
    missing = [item for item in required if not (ROOT / item).exists()]
    if missing:
        raise SystemExit("فایل‌های لازم پیدا نشدند:\n- " + "\n- ".join(missing))

    patch_views()
    patch_forms()
    patch_templates()
    patch_css()

    print("\nتغییرات تسک‌ها و تاریخ شمسی اشباح اعمال شد.")
    print("- مأموریت‌های انجام‌نشده و ارسال‌شده جدا شدند.")
    print("- هر بخش بر اساس روز دسته‌بندی می‌شود.")
    print("- عنوان روزها و مهلت‌ها با تقویم شمسی و ارقام فارسی نمایش داده می‌شوند.")
    print("- ورود، رمزها و منطق اصلی ارسال تسک تغییر داده نشد.")
    print("\nفایل‌های نسخه قبلی با پسوند .before_task_groups.bak پشتیبان‌گیری شدند.")
    print("گام بعد: python manage.py check")


if __name__ == "__main__":
    main()
