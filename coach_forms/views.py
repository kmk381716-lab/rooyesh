import json
import re
import secrets
import uuid
from datetime import datetime, time
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone

from coaches.views import can_access_coaches
from home.utils.jalali import format_jalali_date, parse_jalali_date
from django_forms_workflows.models import FormDefinition, FormField, FormSubmission


FIELD_TYPES = {
    "text": "متن کوتاه",
    "textarea": "متن بلند",
    "number": "عدد",
    "jalali_date": "تاریخ شمسی",
    "select": "تک‌انتخابی",
    "multiselect": "چندانتخابی",
    "file": "عکس و فایل",
}
FILE_EXTENSIONS = "jpg,jpeg,png,gif,webp,pdf,doc,docx,xls,xlsx,txt,csv"


def coach_required(view_func):
    """Use the same coach/superuser access policy as the existing coaches area."""
    @login_required(login_url="/coaches/login/")
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not can_access_coaches(request.user):
            return HttpResponseForbidden("دسترسی به پنل فرم‌ساز فقط برای مربیان مجاز است.")
        return view_func(request, *args, **kwargs)
    return wrapped


def _date_from_post(value, field_label):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return parse_jalali_date(value)
    except ValidationError as exc:
        message = exc.messages[0] if getattr(exc, "messages", None) else str(exc)
        raise ValidationError(f"{field_label}: {message}")


def _as_jalali_date(value):
    return format_jalali_date(value) if value else ""


def _as_jalali_datetime(value):
    return format_jalali_date(value, date_format="%Y/%m/%d") if value else ""


def _field_payload(field):
    choices = field.choices or []
    option_lines = []
    for option in choices:
        if isinstance(option, dict):
            label = str(option.get("label", option.get("value", "")))
            value = str(option.get("value", label))
            option_lines.append(f"{label}|{value}" if label != value else label)
        else:
            option_lines.append(str(option))
    return {
        "id": field.pk,
        "label": field.field_label,
        "type": field.field_type,
        "required": field.required,
        "help_text": field.help_text,
        "options_text": "\n".join(option_lines),
        "allowed_extensions": field.allowed_extensions or FILE_EXTENSIONS,
    }


def _builder_context(form_definition=None, fields_data=None, error=None):
    if fields_data is None:
        fields_data = (
            [_field_payload(field) for field in form_definition.fields.order_by("order")]
            if form_definition else []
        )
    return {
        "form_definition": form_definition,
        "fields_data": fields_data,
        "fields_json": json.dumps(fields_data, ensure_ascii=False),
        "open_date_value": _as_jalali_date(form_definition.open_date) if form_definition else "",
        "end_date_value": _as_jalali_datetime(form_definition.close_date) if form_definition else "",
        "max_submissions_value": form_definition.max_submissions if form_definition else "",
        "is_active_value": form_definition.is_active if form_definition else True,
        "error": error,
        "field_types": FIELD_TYPES,
    }


def _parse_field_payload(raw):
    try:
        fields = json.loads(raw or "[]")
    except (TypeError, json.JSONDecodeError):
        raise ValidationError("ساختار فیلدهای فرم معتبر نیست.")
    if not isinstance(fields, list):
        raise ValidationError("فیلدهای فرم باید به‌صورت فهرست ارسال شوند.")
    if not 1 <= len(fields) <= 30:
        raise ValidationError("هر فرم باید حداقل یک و حداکثر ۳۰ فیلد داشته باشد.")

    normalized = []
    for index, item in enumerate(fields, start=1):
        if not isinstance(item, dict):
            raise ValidationError(f"تعریف فیلد شماره {index} معتبر نیست.")
        label = str(item.get("label", "")).strip()
        field_type = str(item.get("type", "text")).strip()
        if not label:
            raise ValidationError(f"عنوان فیلد شماره {index} را وارد کنید.")
        if len(label) > 200:
            raise ValidationError(f"عنوان فیلد «{label[:40]}» بیش از حد طولانی است.")
        if field_type not in FIELD_TYPES:
            raise ValidationError(f"نوع فیلد «{field_type}» مجاز نیست.")

        choices = None
        if field_type in ("select", "multiselect"):
            raw_options = str(item.get("options_text", "")).splitlines()
            choices = []
            for line in raw_options:
                line = line.strip()
                if not line:
                    continue
                if "|" in line:
                    option_label, option_value = line.split("|", 1)
                    option_label, option_value = option_label.strip(), option_value.strip()
                else:
                    option_label = option_value = line
                if option_label and option_value:
                    choices.append({"label": option_label[:200], "value": option_value[:200]})
            if not choices:
                raise ValidationError(f"برای فیلد «{label}» حداقل یک گزینه تعریف کنید.")

        extensions = str(item.get("allowed_extensions") or FILE_EXTENSIONS).strip()
        extensions = re.sub(r"[^a-zA-Z0-9,]", "", extensions).lower()
        if not extensions:
            extensions = FILE_EXTENSIONS
        normalized.append({
            "id": item.get("id"),
            "label": label,
            "type": field_type,
            "required": item.get("required") is True,
            "help_text": str(item.get("help_text", "")).strip()[:1000],
            "choices": choices,
            "allowed_extensions": extensions if field_type == "file" else "",
            "order": index * 10,
        })
    return normalized


@coach_required
def dashboard(request):
    statuses = [
        "pending_payment", "submitted", "pending_approval",
        "approved", "rejected", "withdrawn",
    ]
    forms = (
        FormDefinition.objects.filter(is_coach_managed=True)
        .annotate(
            registration_count=Count(
                "submissions",
                filter=Q(submissions__status__in=statuses),
                distinct=True,
            )
        )
        .order_by("-updated_at", "-id")
    )
    total_registrations = FormSubmission.objects.filter(
        form_definition__is_coach_managed=True,
        status__in=statuses,
    ).count()
    return render(request, "coach_forms/dashboard.html", {
        "forms": forms,
        "forms_count": forms.count(),
        "total_registrations": total_registrations,
    })


@coach_required
def form_editor(request, form_id=None):
    form_definition = None
    if form_id is not None:
        form_definition = get_object_or_404(
            FormDefinition, pk=form_id, is_coach_managed=True
        )

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        instructions = request.POST.get("instructions", "").strip()
        if not name:
            return render(request, "coach_forms/form_builder.html",
                          _builder_context(form_definition, error="عنوان فرم را وارد کنید."))

        try:
            fields_data = _parse_field_payload(request.POST.get("fields_payload", "[]"))
            open_date = _date_from_post(request.POST.get("open_date"), "تاریخ شروع")
            end_date = _date_from_post(request.POST.get("end_date"), "تاریخ پایان")
            if open_date and end_date and end_date < open_date:
                raise ValidationError("تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد.")

            max_raw = (request.POST.get("max_submissions") or "").strip()
            if max_raw:
                if not max_raw.isascii() or not max_raw.isdecimal() or int(max_raw) < 1:
                    raise ValidationError("محدودیت ثبت‌نام باید یک عدد صحیح بزرگ‌تر از صفر باشد.")
                max_submissions = int(max_raw)
            else:
                max_submissions = None
        except ValidationError as exc:
            message = exc.messages[0] if getattr(exc, "messages", None) else str(exc)
            try:
                fields_data = _parse_field_payload(request.POST.get("fields_payload", "[]"))
            except ValidationError:
                fields_data = []
            return render(request, "coach_forms/form_builder.html",
                          _builder_context(form_definition, fields_data, message))

        is_active = request.POST.get("is_active") == "on"
        close_date = None
        if end_date:
            close_date = timezone.make_aware(
                datetime.combine(end_date, time.max),
                timezone.get_current_timezone(),
            )

        try:
            with transaction.atomic():
                if form_definition is None:
                    form_definition = FormDefinition.objects.create(
                        name=name,
                        slug=f"rooyesh-form-{secrets.token_hex(4)}",
                        description=description or f"فرم ثبت‌نام {name}",
                        instructions=instructions,
                        is_active=is_active,
                        is_listed=False,
                        is_coach_managed=True,
                        requires_login=False,
                        allow_save_draft=False,
                        allow_withdrawal=False,
                        one_per_user=False,
                        enable_auto_save=False,
                        open_date=open_date,
                        close_date=close_date,
                        max_submissions=max_submissions,
                        success_message="ثبت‌نام شما با موفقیت انجام شد.",
                        created_by=request.user,
                    )
                else:
                    form_definition.name = name
                    form_definition.description = description or f"فرم ثبت‌نام {name}"
                    form_definition.instructions = instructions
                    form_definition.is_active = is_active
                    form_definition.open_date = open_date
                    form_definition.close_date = close_date
                    form_definition.max_submissions = max_submissions
                    form_definition.version += 1
                    form_definition.save()

                existing = {
                    field.pk: field
                    for field in form_definition.fields.all()
                }
                retained_ids = []
                for item in fields_data:
                    raw_id = item.get("id")
                    field = existing.get(raw_id) if isinstance(raw_id, int) else None
                    if field is None and isinstance(raw_id, str) and raw_id.isdecimal():
                        field = existing.get(int(raw_id))
                    if field is None:
                        field = FormField(
                            form_definition=form_definition,
                            field_name=f"field_{uuid.uuid4().hex[:12]}",
                        )

                    field.form_definition = form_definition
                    field.field_label = item["label"]
                    field.field_type = item["type"]
                    field.required = item["required"]
                    field.readonly = False
                    field.help_text = item["help_text"]
                    field.order = item["order"]
                    field.width = "full"
                    field.choices = item["choices"]
                    field.allowed_extensions = item["allowed_extensions"]
                    field.max_file_size_mb = 15 if item["type"] == "file" else None
                    field.save()
                    retained_ids.append(field.pk)

                form_definition.fields.exclude(pk__in=retained_ids).delete()

            messages.success(request, "فرم با موفقیت ذخیره شد.")
            return redirect("coach_forms:dashboard")
        except Exception:
            return render(request, "coach_forms/form_builder.html",
                          _builder_context(form_definition, fields_data,
                                           "ذخیره فرم انجام نشد. اطلاعات را بررسی و دوباره تلاش کنید."))

    return render(
        request,
        "coach_forms/form_builder.html",
        _builder_context(form_definition),
    )


def _display_value(field, value):
    if value in (None, ""):
        return "—"
    if field.field_type == "file":
        if isinstance(value, dict):
            return value.get("filename") or "فایل پیوست"
        if isinstance(value, list):
            return "، ".join(
                str(item.get("filename", "فایل")) if isinstance(item, dict) else str(item)
                for item in value
            )
    if field.field_type == "jalali_date":
        try:
            return format_jalali_date(parse_jalali_date(str(value)))
        except (ValidationError, ValueError, TypeError):
            return str(value)
    if isinstance(value, list):
        return "، ".join(str(item) for item in value)
    if isinstance(value, dict):
        return value.get("filename") or json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "بله" if value else "خیر"
    return str(value)


def _registration_rows(form_definition, queryset):
    fields = list(form_definition.fields.exclude(field_type="section").order_by("order"))
    rows = []
    for submission in queryset:
        data = submission.form_data or {}
        rows.append({
            "submission": submission,
            "submitted_at_display": format_jalali_date(submission.submitted_at) if submission.submitted_at else "—",
            "cells": [
                {"label": field.field_label, "value": _display_value(field, data.get(field.field_name))}
                for field in fields
            ],
            "values": [_display_value(field, data.get(field.field_name)) for field in fields],
        })
    return fields, rows


@coach_required
def registration_list(request, form_id):
    form_definition = get_object_or_404(
        FormDefinition, pk=form_id, is_coach_managed=True
    )
    submissions = (
        FormSubmission.objects.filter(form_definition=form_definition)
        .exclude(status="draft")
        .select_related("submitter")
        .order_by("-submitted_at", "-created_at")
    )

    search = request.GET.get("q", "").strip()
    if search:
        submissions = submissions.filter(
            Q(submitter__username__icontains=search)
            | Q(submitter__first_name__icontains=search)
            | Q(submitter__last_name__icontains=search)
        )

    total_count = submissions.count()
    paginator = Paginator(submissions, 30)
    page_obj = paginator.get_page(request.GET.get("page"))
    fields, rows = _registration_rows(form_definition, page_obj.object_list)

    return render(request, "coach_forms/registrations.html", {
        "form_definition": form_definition,
        "fields": fields,
        "rows": rows,
        "page_obj": page_obj,
        "total_count": total_count,
        "search": search,
        "form_url": request.build_absolute_uri(
            f"/forms/{form_definition.slug}/submit/"
        ),
    })


@coach_required
def export_excel(request, form_id):
    form_definition = get_object_or_404(
        FormDefinition, pk=form_id, is_coach_managed=True
    )
    submissions = (
        FormSubmission.objects.filter(form_definition=form_definition)
        .exclude(status="draft")
        .select_related("submitter")
        .order_by("-submitted_at", "-created_at")
    )
    fields, rows = _registration_rows(form_definition, submissions)

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
    except ImportError:
        return HttpResponse("کتابخانه openpyxl نصب نیست.", status=501)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "ثبت‌نام‌ها"
    sheet.sheet_view.rightToLeft = True
    sheet.freeze_panes = "A2"

    headers = ["شناسه", "ثبت‌کننده", "وضعیت", "تاریخ ثبت"]
    headers.extend(field.field_label for field in fields)
    for column, title in enumerate(headers, 1):
        cell = sheet.cell(row=1, column=column, value=title)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="24345B")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for row_index, row in enumerate(rows, 2):
        submission = row["submission"]
        submitter = submission.submitter
        submitter_label = (
            (submitter.get_full_name() or submitter.username)
            if submitter else "ثبت‌نام عمومی"
        )
        values = [
            submission.pk,
            submitter_label,
            submission.get_status_display(),
            row["submitted_at_display"],
            *row["values"],
        ]
        for column, value in enumerate(values, 1):
            safe_value = str(value) if value is not None else ""
            if safe_value.startswith(("=", "+", "-", "@")):
                safe_value = "'" + safe_value
            cell = sheet.cell(row=row_index, column=column, value=safe_value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for column_cells in sheet.columns:
        column_letter = column_cells[0].column_letter
        max_length = max((len(str(cell.value or "")) for cell in column_cells[:100]), default=12)
        sheet.column_dimensions[column_letter].width = min(max(max_length + 3, 14), 36)
    sheet.auto_filter.ref = sheet.dimensions
    sheet.row_dimensions[1].height = 30

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="registrations_{form_definition.slug}.xlsx"'
    )
    workbook.save(response)
    return response


@coach_required
def export_pdf(request, form_id):
    form_definition = get_object_or_404(
        FormDefinition, pk=form_id, is_coach_managed=True
    )
    submissions = (
        FormSubmission.objects.filter(form_definition=form_definition)
        .exclude(status="draft")
        .select_related("submitter")
        .order_by("-submitted_at", "-created_at")
    )
    fields, rows = _registration_rows(form_definition, submissions)
    html = render_to_string("coach_forms/registration_pdf.html", {
        "form_definition": form_definition,
        "fields": fields,
        "rows": rows,
        "generated_at": format_jalali_date(timezone.now()),
    })
    try:
        from weasyprint import HTML
        from django_forms_workflows.pdf import pdf_url_fetcher
    except ImportError:
        return HttpResponse(
            "برای ساخت PDF، بسته WeasyPrint باید روی سرور نصب باشد.",
            status=501,
            content_type="text/plain; charset=utf-8",
        )

    try:
        pdf_bytes = HTML(
            string=html,
            base_url=request.build_absolute_uri("/"),
            url_fetcher=pdf_url_fetcher(),
        ).write_pdf()
    except Exception:
        return HttpResponse(
            "ساخت فایل PDF با خطا روبه‌رو شد. وابستگی‌های سیستمی WeasyPrint را بررسی کنید.",
            status=500,
            content_type="text/plain; charset=utf-8",
        )

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="registrations_{form_definition.slug}.pdf"'
    )
    return response
