from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def read_required(relative: str) -> str:
    path = ROOT / relative
    if not path.exists():
        raise SystemExit(f"فایل پیدا نشد: {relative}\nاسکریپت را کنار manage.py اجرا کن.")
    return path.read_text(encoding="utf-8")


def backup_and_write(relative: str, new: str) -> None:
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        backup = path.with_suffix(path.suffix + ".before_excel_export.bak")
        if not backup.exists():
            backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    path.write_text(new, encoding="utf-8")


REPORTS_PY = r'''from io import BytesIO
from urllib.parse import quote

from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo

from home.utils.jalali import format_jalali_date, parse_jalali_date

from .models import AshbahMember, Task, TaskSubmission
from .views import manager_required


EXCEL_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
EXCEL_MAX_CELL_TEXT = 32767


def _jalali_date(value):
    return format_jalali_date(value, "%Y/%m/%d") if value else ""


def _jalali_datetime(value):
    return format_jalali_date(value, "%Y/%m/%d %H:%M") if value else ""


def _safe_text(value):
    """Store user content as plain text, never as an Excel formula."""
    if value is None:
        return ""
    value = str(value)
    if value.startswith(("=", "+", "-", "@")):
        value = "'" + value
    # Excel limits one cell to 32,767 characters. Keep the complete answer
    # in the workbook by splitting an unusually long field across continuation
    # rows in its dedicated response sheet (ordinary answers remain one cell).
    return value


def _status_label(submission):
    return submission.get_status_display() if submission else "پاسخی ثبت نشده"


def _member_status(member):
    return "فعال" if member.is_active else "غیرفعال"


def _task_type(task):
    return task.get_task_type_display()


def _split_long_text(value, limit=EXCEL_MAX_CELL_TEXT):
    value = _safe_text(value)
    if not value:
        return [""]
    return [value[index:index + limit] for index in range(0, len(value), limit)]


def _style_sheet(ws, title, subtitle, headers, rows, table_name, widths, text_columns=()):
    ws.sheet_view.rightToLeft = True
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    column_count = len(headers)

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=column_count)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=column_count)
    title_cell = ws.cell(row=1, column=1, value=title)
    title_cell.fill = PatternFill("solid", fgColor="21183B")
    title_cell.font = Font(name="Aptos", size=16, bold=True, color="FFFFFF")
    title_cell.alignment = Alignment(horizontal="right", vertical="center")
    ws.row_dimensions[1].height = 34

    subtitle_cell = ws.cell(row=2, column=1, value=subtitle)
    subtitle_cell.fill = PatternFill("solid", fgColor="EEE8FA")
    subtitle_cell.font = Font(name="Aptos", size=10, color="46356B")
    subtitle_cell.alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 30

    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col, value=header)
        cell.fill = PatternFill("solid", fgColor="7551B8")
        cell.font = Font(name="Aptos", size=10, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="medium", color="4D347F"))
    ws.row_dimensions[4].height = 34

    body_border = Border(bottom=Side(style="hair", color="DDD6E8"))
    text_columns = set(text_columns)
    for row_index, row in enumerate(rows, start=5):
        max_text_len = 0
        for col_index, value in enumerate(row, start=1):
            if isinstance(value, str):
                value = _safe_text(value)
                max_text_len = max(max_text_len, min(len(value), 500))
            cell = ws.cell(row=row_index, column=col_index, value=value)
            cell.font = Font(name="Aptos", size=10, color="252033")
            cell.alignment = Alignment(
                horizontal="right",
                vertical="top",
                wrap_text=(col_index in text_columns) or isinstance(value, str),
            )
            cell.border = body_border
            if row_index % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="F7F4FC")
        ws.row_dimensions[row_index].height = min(90, max(26, 18 + max_text_len // 48 * 14))

    last_row = max(4, 4 + len(rows))
    last_col_letter = ws.cell(row=4, column=column_count).column_letter
    ws.auto_filter.ref = f"A4:{last_col_letter}{last_row}"
    if rows:
        table = Table(displayName=table_name, ref=f"A4:{last_col_letter}{last_row}")
        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium4",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )
        ws.add_table(table)

    for col_index, width in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=4, column=col_index).column_letter].width = width
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_view.zoomScale = 85


def _checklist_data(task):
    submission = getattr(task, "submission", None)
    if not submission:
        return [], {}, 0, 0, "0%", ""
    items = list(task.items.all())
    completion_map = {
        completion.item_id: completion
        for completion in submission.completed_items.all()
    }
    completed_count = sum(
        1 for item in items
        if completion_map.get(item.id) and completion_map[item.id].is_completed
    )
    total_count = len(items)
    percent = round((completed_count / total_count) * 100) if total_count else 0
    multiline = "\n".join(
        ("✓ " if completion_map.get(item.id) and completion_map[item.id].is_completed else "□ ")
        + item.title
        for item in items
    )
    return items, completion_map, completed_count, total_count, f"{percent}%", multiline


def _build_workbook(members, tasks, start_date, end_date):
    workbook = Workbook()
    summary_ws = workbook.active
    summary_ws.title = "خلاصه اعضا"
    members_ws = workbook.create_sheet("اطلاعات اعضا")
    all_tasks_ws = workbook.create_sheet("همه تسک‌ها")
    checklist_ws = workbook.create_sheet("جزئیات تیک‌دار")
    written_ws = workbook.create_sheet("پاسخ‌های متنی")

    tasks_by_member = {member.id: [] for member in members}
    for task in tasks:
        tasks_by_member.setdefault(task.member_id, []).append(task)

    summary_rows, member_rows, all_task_rows = [], [], []
    checklist_rows, written_rows = [], []

    for member in members:
        member_tasks = tasks_by_member.get(member.id, [])
        pending_count = sum(1 for task in member_tasks if task.submission.status == TaskSubmission.PENDING)
        progress_count = sum(1 for task in member_tasks if task.submission.status == TaskSubmission.IN_PROGRESS)
        revision_count = sum(1 for task in member_tasks if task.submission.status == TaskSubmission.REVISION)
        submitted_count = sum(1 for task in member_tasks if task.submission.status == TaskSubmission.SUBMITTED)
        approved_count = sum(1 for task in member_tasks if task.submission.status == TaskSubmission.APPROVED)
        checklist_count = sum(1 for task in member_tasks if task.task_type == Task.CHECKLIST)
        written_count = sum(1 for task in member_tasks if task.task_type == Task.WRITTEN)
        answer_count = sum(
            1 for task in member_tasks
            if task.task_type == Task.WRITTEN and (task.submission.written_answer or "").strip()
        )
        summary_rows.append([
            member.id, member.full_name, member.username, _member_status(member),
            _jalali_date(member.created_at), len(member_tasks), checklist_count,
            written_count, pending_count, progress_count, submitted_count,
            approved_count, revision_count, answer_count, _jalali_datetime(member.last_login),
        ])
        member_rows.append([
            member.id, member.full_name, member.username, _member_status(member),
            _jalali_datetime(member.created_at), _jalali_datetime(member.last_login),
            "بله" if member.must_change_password else "خیر",
            len(member_tasks),
        ])

    for task in tasks:
        member = task.member
        submission = getattr(task, "submission", None)
        status = _status_label(submission)
        items, completion_map, completed_count, total_count, progress, checklist_text = _checklist_data(task) if task.task_type == Task.CHECKLIST else ([], {}, 0, 0, "", "")
        answer = submission.written_answer if submission and task.task_type == Task.WRITTEN else ""
        answer_for_overview = (
            answer if len(answer or "") <= EXCEL_MAX_CELL_TEXT
            else "پاسخ کامل به دلیل طول زیاد در برگه «پاسخ‌های متنی» در چند ردیف پیوسته آمده است."
        )
        created_by = getattr(task, "created_by", None)
        manager_name = created_by.display_name if created_by else ""
        member_fields = [
            member.id, member.full_name, member.username, _member_status(member),
            _jalali_date(member.created_at),
        ]
        task_fields = [
            task.id, task.title, _task_type(task), task.description,
            _jalali_datetime(task.created_at), _jalali_date(task.due_date),
            status, _jalali_datetime(submission.submitted_at) if submission else "",
            _jalali_datetime(submission.reviewed_at) if submission else "",
            _jalali_datetime(submission.updated_at) if submission else "",
            submission.review_note if submission else "", manager_name,
        ]
        all_task_rows.append(member_fields + task_fields + [
            answer_for_overview, checklist_text, total_count, completed_count, progress,
        ])

        if task.task_type == Task.CHECKLIST:
            if not items:
                checklist_rows.append(member_fields + [
                    task.id, task.title, task.description, _jalali_datetime(task.created_at),
                    _jalali_date(task.due_date), "", "موردی تعریف نشده", "—", progress,
                    status, _jalali_datetime(submission.submitted_at) if submission else "",
                    _jalali_datetime(submission.reviewed_at) if submission else "",
                    _jalali_datetime(submission.updated_at) if submission else "",
                    submission.review_note if submission else "", manager_name,
                ])
            else:
                for item in items:
                    completion = completion_map.get(item.id)
                    done = bool(completion and completion.is_completed)
                    checklist_rows.append(member_fields + [
                        task.id, task.title, task.description, _jalali_datetime(task.created_at),
                        _jalali_date(task.due_date), item.id, item.title,
                        "انجام شده" if done else "انجام نشده", progress, status,
                        _jalali_datetime(submission.submitted_at) if submission else "",
                        _jalali_datetime(submission.reviewed_at) if submission else "",
                        _jalali_datetime(submission.updated_at) if submission else "",
                        submission.review_note if submission else "", manager_name,
                    ])
        else:
            # Keep the entire written response. If it exceeds Excel's per-cell
            # limit, split it over continuation rows with the same task/member context.
            chunks = _split_long_text(answer)
            for part_index, chunk in enumerate(chunks, start=1):
                written_rows.append(member_fields + [
                    task.id, task.title, task.description,
                    _jalali_datetime(task.created_at), _jalali_date(task.due_date),
                    part_index, len(chunks), chunk, status,
                    _jalali_datetime(submission.submitted_at) if submission else "",
                    _jalali_datetime(submission.reviewed_at) if submission else "",
                    _jalali_datetime(submission.updated_at) if submission else "",
                    submission.review_note if submission else "", manager_name,
                ])

    range_text = f"از {_jalali_date(start_date)} تا {_jalali_date(end_date)}"
    subtitle = f"بازه بر اساس تاریخ تخصیص تسک · {range_text} · اطلاعات اعضا شامل همه اعضای ثبت‌شده است"

    _style_sheet(
        summary_ws, "خلاصه عملکرد اعضای اشباح", subtitle,
        [
            "شناسه عضو", "نام و نام خانوادگی", "نام کاربری", "وضعیت حساب",
            "تاریخ عضویت", "کل تسک‌های بازه", "تسک تیک‌دار", "تسک متنی",
            "شروع‌نشده", "در حال انجام", "ارسال‌شده / منتظر بررسی",
            "تأییدشده", "نیازمند اصلاح", "پاسخ متنی ثبت‌شده", "آخرین ورود",
        ],
        summary_rows, "AshbahSummary",
        [12, 25, 19, 14, 17, 16, 13, 13, 13, 14, 23, 14, 16, 20, 21],
    )
    _style_sheet(
        members_ws, "اطلاعات اعضای اشباح", "فهرست کامل حساب‌های اعضا؛ حتی اعضایی که در بازه انتخابی تسکی نداشته‌اند",
        ["شناسه عضو", "نام و نام خانوادگی", "نام کاربری", "وضعیت حساب", "تاریخ ایجاد حساب", "آخرین ورود", "نیاز به تغییر رمز در ورود", "تعداد تسک در بازه"],
        member_rows, "AshbahMemberRoster", [12, 25, 19, 14, 21, 21, 23, 17],
    )
    _style_sheet(
        all_tasks_ws, "پرونده کامل تسک‌ها", f"هر ردیف یک تسک است؛ پاسخ متنی یا فهرست تمام موارد تیک‌دار هم در همین برگه آمده است · {range_text}",
        [
            "شناسه عضو", "نام عضو", "نام کاربری", "وضعیت حساب", "تاریخ عضویت",
            "شناسه تسک", "عنوان تسک", "نوع تسک", "شرح کامل تسک", "تاریخ تخصیص",
            "مهلت انجام", "وضعیت فعلی", "تاریخ ارسال", "تاریخ بررسی", "آخرین بروزرسانی پاسخ",
            "یادداشت مربی", "تعریف‌کننده تسک", "پاسخ متنی کامل", "فهرست موارد تیک‌دار با وضعیت",
            "تعداد کل موارد", "موارد انجام‌شده", "درصد پیشرفت",
        ],
        all_task_rows, "AshbahAllTasks",
        [12, 24, 18, 13, 17, 12, 27, 16, 42, 21, 16, 20, 21, 21, 21, 38, 20, 48, 42, 14, 15, 15],
        text_columns=(9, 15, 17, 18),
    )
    _style_sheet(
        checklist_ws, "جزئیات تسک‌های تیک‌دار", f"هر ردیف یک مورد از چک‌لیست است؛ مشخصات عضو و کل اطلاعات تسک در هر ردیف تکرار شده است · {range_text}",
        [
            "شناسه عضو", "نام عضو", "نام کاربری", "وضعیت حساب", "تاریخ عضویت",
            "شناسه تسک", "عنوان تسک", "شرح تسک", "تاریخ تخصیص", "مهلت انجام",
            "شناسه مورد", "متن مورد چک‌لیست", "وضعیت مورد", "درصد پیشرفت تسک",
            "وضعیت کلی تسک", "تاریخ ارسال", "تاریخ بررسی", "آخرین بروزرسانی پاسخ", "یادداشت مربی", "تعریف‌کننده تسک",
        ],
        checklist_rows, "AshbahChecklistDetails",
        [12, 24, 18, 13, 17, 12, 27, 40, 21, 16, 12, 36, 16, 17, 20, 21, 21, 21, 38, 20],
        text_columns=(8, 12, 18),
    )
    _style_sheet(
        written_ws, "پاسخ‌های کامل متنی", f"متن پاسخ عضو عیناً در فایل درج شده است؛ پاسخ‌های خیلی طولانی در چند ردیف پیوسته می‌شوند · {range_text}",
        [
            "شناسه عضو", "نام عضو", "نام کاربری", "وضعیت حساب", "تاریخ عضویت",
            "شناسه تسک", "عنوان تسک", "شرح تسک", "تاریخ تخصیص", "مهلت انجام",
            "بخش پاسخ", "تعداد بخش‌ها", "متن کامل پاسخ / ادامه پاسخ", "وضعیت کلی تسک",
            "تاریخ ارسال", "تاریخ بررسی", "آخرین بروزرسانی پاسخ", "یادداشت مربی", "تعریف‌کننده تسک",
        ],
        written_rows, "AshbahWrittenAnswers",
        [12, 24, 18, 13, 17, 12, 27, 40, 21, 16, 12, 13, 60, 20, 21, 21, 21, 38, 20],
        text_columns=(8, 13, 17),
    )
    return workbook


@manager_required
@require_GET
def task_report(request):
    start_raw = request.GET.get("from_date", "").strip()
    end_raw = request.GET.get("to_date", "").strip()
    errors = []
    if not start_raw and not end_raw:
        return render(request, "ashbah/task_report.html", {
            "from_date": "", "to_date": "", "errors": errors,
        })
    if not start_raw or not end_raw:
        errors.append("هر دو تاریخ شروع و پایان را وارد کن.")

    start_date = end_date = None
    if not errors:
        try:
            start_date = parse_jalali_date(start_raw)
            end_date = parse_jalali_date(end_raw)
            if start_date is None or end_date is None:
                errors.append("تاریخ شروع و پایان الزامی است.")
            elif start_date > end_date:
                errors.append("تاریخ شروع نباید بعد از تاریخ پایان باشد.")
        except ValidationError as exc:
            errors.extend(exc.messages)
        except (TypeError, ValueError):
            errors.append("تاریخ را به شکل ۱۴۰۵/۰۹/۱۲ وارد کن.")

    if errors:
        return render(request, "ashbah/task_report.html", {
            "from_date": start_raw, "to_date": end_raw, "errors": errors,
        })

    tasks = list(
        Task.objects.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
        )
        .select_related("member", "created_by", "submission")
        .prefetch_related("items", "submission__completed_items")
        .order_by("member__full_name", "created_at", "id")
    )
    members = list(AshbahMember.objects.all().order_by("full_name", "id"))

    workbook = _build_workbook(members, tasks, start_date, end_date)
    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    filename = f"ashbah-full-report-{start_date.strftime('%Y-%m-%d')}-to-{end_date.strftime('%Y-%m-%d')}.xlsx"
    response = HttpResponse(output.getvalue(), content_type=EXCEL_CONTENT_TYPE)
    response["Content-Disposition"] = (
        f'attachment; filename="ashbah-report.xlsx"; filename*=UTF-8\'\'{quote(filename)}'
    )
    response["Cache-Control"] = "no-store"
    return response
'''

REPORT_TEMPLATE = r'''{% extends "ashbah/base.html" %}
{% block title %}گزارش کامل اکسل اعضا | اشباح{% endblock %}
{% block content %}
<section class="report-page">
    <a class="back-link" href="{% url 'ashbah:manager_dashboard' %}">← بازگشت به داشبورد</a>
    <div class="report-hero">
        <span class="section-kicker">CREW REPORT / EXCEL</span>
        <h1>پرونده کامل <span>اعضای اشباح</span></h1>
        <p>اطلاعات اعضا، مشخصات هر مأموریت، پاسخ کامل متنی، جزئیات تک‌تک تیک‌ها و نتیجه بررسی مربی در یک فایل اکسل.</p>
        <div class="report-badges"><span>👤 اطلاعات همه اعضا</span><span>☑ ریز موارد تیک‌دار</span><span>✍️ متن کامل پاسخ‌ها</span><span>📅 تاریخ شمسی</span></div>
    </div>

    <div class="report-panel">
        <div class="report-panel-head">
            <div><span class="section-kicker">DATE FILTER</span><h2>انتخاب بازه زمانی</h2></div>
            <span class="report-file-icon">📊</span>
        </div>
        <p class="report-help">فیلتر بر اساس <strong>تاریخ تعریف و اختصاص تسک</strong> است؛ تاریخ ارسال و بررسی نیز جداگانه داخل گزارش ثبت می‌شود. مثال: ۱۴۰۵/۰۹/۱۶</p>
        {% if errors %}<div class="report-errors">{% for error in errors %}<p>{{ error }}</p>{% endfor %}</div>{% endif %}
        <form method="get" class="report-form">
            <label>از تاریخ<input type="text" name="from_date" value="{{ from_date }}" placeholder="۱۴۰۵/۰۹/۰۱" inputmode="numeric" autocomplete="off" required></label>
            <label>تا تاریخ<input type="text" name="to_date" value="{{ to_date }}" placeholder="۱۴۰۵/۰۹/۳۰" inputmode="numeric" autocomplete="off" required></label>
            <button type="submit" class="btn btn-primary report-submit">دریافت پرونده اکسل کامل <span>↓</span></button>
        </form>
        <div class="report-note"><span>💡</span><p>همه اعضا در برگه اطلاعات اعضا و خلاصه دیده می‌شوند؛ حتی اگر در این بازه تسکی نداشته باشند. متن پاسخ‌ها عیناً داخل اکسل می‌آید. هیچ رمز عبوری در گزارش قرار نمی‌گیرد.</p></div>
    </div>

    <div class="report-sheet-grid report-sheet-grid-five">
        <article><span>01</span><h3>خلاصه اعضا</h3><p>آمار تسک‌ها و وضعیت عملکرد هر عضو در بازه انتخابی.</p></article>
        <article><span>02</span><h3>اطلاعات اعضا</h3><p>فهرست تمام اعضا، نام کاربری، وضعیت حساب و تاریخ عضویت.</p></article>
        <article><span>03</span><h3>همه تسک‌ها</h3><p>یک ردیف کامل برای هر مأموریت، همراه با شرح، مهلت، پاسخ و نتیجه.</p></article>
        <article><span>04</span><h3>جزئیات تیک‌دار</h3><p>هر تیک به‌صورت یک ردیف مستقل با وضعیت انجام.</p></article>
        <article><span>05</span><h3>پاسخ‌های متنی</h3><p>متن کامل پاسخ دانش‌آموز، بدون جایگزینی با آمار یا خلاصه.</p></article>
    </div>
</section>
{% endblock %}
'''

DASHBOARD_CARD = r'''
<section class="content-card reveal report-dashboard-card">
    <div class="content-card-head">
        <div><span class="section-kicker">EXPORT / EXCEL</span><h2>پرونده کامل اعضا</h2></div>
        <span class="heading-hint">جزئیات، پاسخ‌ها و سوابق 📊</span>
    </div>
    <p>اطلاعات همه اعضا و تمام جزئیات تسک‌ها و پاسخ‌هایشان را در بازه دلخواه اکسل بگیر.</p>
    <a class="btn btn-primary" href="{% url 'ashbah:task_report' %}">ساخت گزارش اکسل کامل <b>↓</b></a>
</section>
'''

REPORT_CSS = r'''
/* Complete Excel report page */
.report-page { max-width: 1120px; margin: 0 auto; }
.report-page > .back-link { display: inline-block; margin-bottom: 20px; }
.report-hero { position: relative; overflow: hidden; padding: 38px; border: 1px solid var(--border, rgba(167,139,250,.2)); border-radius: 26px; background: radial-gradient(circle at 82% 18%, rgba(147,93,235,.2), transparent 34%), var(--card, rgba(22,19,35,.92)); box-shadow: 0 20px 60px rgba(27,15,51,.12); }
.report-hero h1 { margin: 13px 0 8px; font-size: clamp(26px,4vw,39px); }
.report-hero h1 span { color: var(--primary, #a78bfa); }
.report-hero p, .report-help { color: var(--muted, #9690a6); line-height: 2; font-size: 13px; }
.report-badges { display: flex; gap: 9px; flex-wrap: wrap; margin-top: 21px; }
.report-badges span { padding: 8px 12px; border: 1px solid var(--border, rgba(167,139,250,.2)); border-radius: 30px; background: var(--surface, rgba(255,255,255,.04)); font-size: 11px; }
.report-panel { margin-top: 18px; padding: 30px; border: 1px solid var(--border, rgba(167,139,250,.2)); border-radius: 23px; background: var(--card, rgba(22,19,35,.92)); }
.report-panel-head { display:flex; align-items:center; justify-content:space-between; gap:16px; }
.report-panel-head h2 { margin: 7px 0; font-size: 21px; }
.report-file-icon { display:grid; place-items:center; width:56px; height:56px; border-radius:17px; background:rgba(127,83,225,.13); font-size:27px; }
.report-help { margin: 8px 0 21px; }
.report-form { display:grid; grid-template-columns:1fr 1fr auto; align-items:end; gap:13px; }
.report-form label { display:grid; gap:8px; font-size:12px; font-weight:700; }
.report-form input { width:100%; min-height:48px; padding:11px 14px; direction:ltr; text-align:right; border:1px solid var(--border, rgba(167,139,250,.25)); border-radius:12px; background:var(--input-bg, rgba(10,9,17,.6)); color:var(--text, #f5f2fb); font:inherit; }
.report-form input:focus { outline:2px solid rgba(139,92,246,.2); border-color:#9b79e8; }
.report-submit { min-height:48px; white-space:nowrap; }
.report-note { display:flex; align-items:flex-start; gap:10px; margin-top:20px; padding:13px 15px; border-radius:13px; background:rgba(139,92,246,.08); color:var(--muted, #9690a6); }
.report-note p { margin:0; font-size:11px; line-height:2; }
.report-errors { margin:14px 0; padding:12px 15px; border:1px solid rgba(239,68,68,.25); border-radius:12px; background:rgba(239,68,68,.07); color:#f87171; font-size:12px; }
.report-errors p { margin:3px 0; }
.report-sheet-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:13px; margin-top:18px; }
.report-sheet-grid-five { grid-template-columns:repeat(5,1fr); }
.report-sheet-grid article { padding:20px; border:1px solid var(--border, rgba(167,139,250,.2)); border-radius:18px; background:var(--surface, rgba(255,255,255,.035)); transition:transform .25s ease, box-shadow .25s ease; }
.report-sheet-grid article:hover { transform:translateY(-5px); box-shadow:0 12px 30px rgba(95,65,155,.12); }
.report-sheet-grid article > span { color:var(--primary, #a78bfa); font-size:11px; letter-spacing:2px; }
.report-sheet-grid h3 { margin:10px 0 5px; font-size:14px; }
.report-sheet-grid p { margin:0; color:var(--muted, #9690a6); font-size:10px; line-height:2; }
.report-dashboard-card { margin-top:18px; }
.report-dashboard-card > p { color:var(--muted, #9690a6); font-size:12px; line-height:2; }
@media (max-width:980px) { .report-sheet-grid-five { grid-template-columns:repeat(3,1fr); } }
@media (max-width:760px) { .report-form { grid-template-columns:1fr; } .report-sheet-grid, .report-sheet-grid-five { grid-template-columns:1fr; } .report-hero { padding:25px 21px; } .report-panel { padding:21px; } }
'''


def patch_urls():
    relative = "ashbah/urls.py"
    old = read_required(relative)
    new = old
    if "from . import reports" not in new:
        if "from . import views" not in new:
            raise SystemExit("import views در ashbah/urls.py پیدا نشد.")
        new = new.replace("from . import views", "from . import views, reports", 1)
    if 'name="task_report"' not in new:
        route = '    path("manager/reports/", reports.task_report, name="task_report"),\n'
        start = new.find("urlpatterns = [")
        if start < 0:
            raise SystemExit("urlpatterns در ashbah/urls.py پیدا نشد.")
        insert_at = new.find("\n", start) + 1
        new = new[:insert_at] + route + new[insert_at:]
    if new != old:
        backup_and_write(relative, new)


def patch_dashboard():
    relative = "ashbah/templates/ashbah/manager_dashboard.html"
    old = read_required(relative)
    if "task_report" in old:
        return
    marker = "{% endblock %}"
    if marker not in old:
        raise SystemExit("انتهای قالب داشبورد مدیریت پیدا نشد.")
    head, tail = old.rsplit(marker, 1)
    backup_and_write(relative, head.rstrip() + "\n\n" + DASHBOARD_CARD.strip() + "\n" + marker + tail)


def patch_css():
    relative = "ashbah/static/ashbah/css/ashbah.css"
    path = ROOT / relative
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if "/* Complete Excel report page */" in old:
        return
    backup_and_write(relative, old.rstrip() + "\n\n" + REPORT_CSS.strip() + "\n")


def main():
    if not (ROOT / "manage.py").exists():
        raise SystemExit("این فایل باید در پوشه اصلی پروژه و کنار manage.py اجرا شود.")
    if not (ROOT / "home/utils/jalali.py").exists():
        raise SystemExit("ابزار تاریخ شمسی home/utils/jalali.py پیدا نشد.")
    if not (ROOT / "ashbah/models.py").exists() or not (ROOT / "ashbah/views.py").exists():
        raise SystemExit("اپ اشباح نصب نشده است؛ ابتدا نصب اولیه اشباح را انجام بده.")

    try:
        compile(REPORTS_PY, "ashbah/reports.py", "exec")
    except SyntaxError as exc:
        raise SystemExit(f"خطای نحوی در کد گزارش: {exc}")

    backup_and_write("ashbah/reports.py", REPORTS_PY)
    backup_and_write("ashbah/templates/ashbah/task_report.html", REPORT_TEMPLATE)
    patch_urls()
    patch_dashboard()
    patch_css()

    print("\nگزارش کامل اکسل اشباح نصب شد.")
    print("برگه‌ها: خلاصه اعضا / اطلاعات اعضا / همه تسک‌ها / جزئیات تیک‌دار / پاسخ‌های متنی")
    print("متن کامل پاسخ‌ها، شرح تسک، تاریخ‌های شمسی، مهلت، ارسال، بررسی و یادداشت مربی درج می‌شوند.")
    print("هیچ رمز عبوری در گزارش خروجی قرار نمی‌گیرد.")
    print("اکنون اجرا کن:")
    print("  python manage.py check")
    print("  python manage.py runserver")
    print("آدرس گزارش: http://127.0.0.1:8000/ashbah/manager/reports/")


if __name__ == "__main__":
    main()
