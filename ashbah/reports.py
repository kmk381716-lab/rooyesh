from io import BytesIO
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
