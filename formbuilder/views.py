
import json
import uuid
from .forms import (
    DynamicFormCreateForm,
    DynamicFormSettingsForm,
)
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from home.utils.jalali import parse_jalali_date

from .models import (
    DynamicForm,
    FormField,
    FormOption,
)
from .forms import DynamicFormCreateForm


# ============================================================
# ACCESS
# ============================================================

def is_form_manager(user):
    return user.is_authenticated and user.is_superuser


form_manager_required = user_passes_test(
    is_form_manager,
    login_url="/coaches/login/"
)


def json_body(request):

    try:
        return json.loads(request.body.decode("utf-8"))

    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def json_error(message, status=400):

    return JsonResponse(
        {
            "success": False,
            "message": message,
        },
        status=status,
    )


def json_success(message, **extra):

    return JsonResponse(
        {
            "success": True,
            "message": message,
            **extra,
        }
    )


def parse_boolean(value):

    if isinstance(value, bool):
        return value

    return str(value).lower() in ("true", "1", "yes", "on")


# ============================================================
# DASHBOARD
# ============================================================

@form_manager_required
def form_dashboard(request):

    forms = (
        DynamicForm.objects
        .annotate(total_submissions=Count("submissions"))
        .order_by("-created_at")
    )

    context = {
        "forms": forms,

        "total_forms": DynamicForm.objects.count(),

        "published_forms": DynamicForm.objects.filter(
            status=DynamicForm.Status.PUBLISHED
        ).count(),

        "draft_forms": DynamicForm.objects.filter(
            status=DynamicForm.Status.DRAFT
        ).count(),

        "disabled_forms": DynamicForm.objects.filter(
            status=DynamicForm.Status.DISABLED
        ).count(),

        "total_submissions": sum(
            item.total_submissions for item in forms
        ),
    }

    return render(
        request,
        "formbuilder/dashboard.html",
        context
    )


# ============================================================
# CREATE FORM
# ============================================================

@form_manager_required
def form_create(request):

    if request.method == "POST":

        form = DynamicFormCreateForm(request.POST)

        if form.is_valid():

            new_form = form.save(commit=False)

            new_form.created_by = request.user

            new_form.status = DynamicForm.Status.DRAFT

            new_form.save()

            messages.success(
                request,
                "فرم جدید با موفقیت ایجاد شد."
            )

            return redirect(
                "formbuilder:builder",
                pk=new_form.pk
            )

    else:

        form = DynamicFormCreateForm()

    return render(
        request,
        "formbuilder/form_create.html",
        {"form": form}
    )


# ============================================================
# FORM BUILDER PAGE
# ============================================================

@form_manager_required
def form_builder(request, pk):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    fields = (
        dynamic_form.fields
        .prefetch_related("options")
        .all()
    )

    return render(
        request,
        "formbuilder/builder.html",
        {
            "dynamic_form": dynamic_form,
            "fields": fields,
        }
    )


# ============================================================
# CREATE FIELD
# ============================================================

@form_manager_required
@require_POST
def field_create(request, pk):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    data = json_body(request)

    if data is None:
        return json_error("اطلاعات ارسال‌شده معتبر نیست.")

    field_type = data.get("field_type")

    valid_types = dict(FormField.FieldType.choices)

    if field_type not in valid_types:
        return json_error("نوع فیلد معتبر نیست.")

    is_layout = field_type in [
        FormField.FieldType.HEADING,
        FormField.FieldType.DESCRIPTION,
        FormField.FieldType.DIVIDER,
    ]

    last_field = dynamic_form.fields.order_by(
        "-position"
    ).first()

    position = last_field.position + 1 if last_field else 1

    field = FormField(
        form=dynamic_form,
        field_type=field_type,
        label="" if is_layout else "فیلد جدید",
        content=(
            "عنوان جدید" if field_type == FormField.FieldType.HEADING
            else "توضیحات جدید"
            if field_type == FormField.FieldType.DESCRIPTION
            else ""
        ),
        required=False,
        position=position,
        key=f"field_{uuid.uuid4().hex[:16]}",
    )

    try:
        field.full_clean()
        field.save()

    except ValidationError as exc:
        return json_error(str(exc))

    return json_success(
        "فیلد اضافه شد.",
        field_id=field.pk,
    )


# ============================================================
# UPDATE FIELD
# ============================================================

@form_manager_required
@require_POST
def field_update(request, pk, field_id):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    field = get_object_or_404(
        FormField,
        pk=field_id,
        form=dynamic_form
    )

    data = json_body(request)

    if data is None:
        return json_error("اطلاعات ارسال‌شده معتبر نیست.")

    allowed_fields = [
        "label",
        "content",
        "placeholder",
        "help_text",
        "default_value",
        "required",
        "is_active",
        "min_length",
        "max_length",
        "min_number",
        "max_number",
        "min_date",
        "max_date",
        "min_time",
        "max_time",
        "regex_pattern",
        "validation_message",
    ]

    try:

        for name in allowed_fields:

            if name not in data:
                continue

            value = data[name]

            if name in ["required", "is_active"]:
                value = parse_boolean(value)

            elif name in ["min_date", "max_date"]:
                value = parse_jalali_date(value) if value else None

            else:
                model_field = FormField._meta.get_field(name)

                if value == "" and model_field.null:
                    value = None

                else:
                    value = model_field.to_python(value)

            setattr(field, name, value)

        if field.is_layout_field:
            field.required = False

        field.full_clean()

        field.save()

    except (ValidationError, ValueError, TypeError) as exc:
        return json_error(str(exc))

    return json_success("تغییرات فیلد ذخیره شد.")


# ============================================================
# DELETE FIELD
# ============================================================

@form_manager_required
@require_POST
def field_delete(request, pk, field_id):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    field = get_object_or_404(
        FormField,
        pk=field_id,
        form=dynamic_form
    )

    field.delete()

    return json_success("فیلد حذف شد.")


# ============================================================
# REORDER FIELDS
# ============================================================

@form_manager_required
@require_POST
def field_reorder(request, pk):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    data = json_body(request)

    if data is None:
        return json_error("اطلاعات ارسال‌شده معتبر نیست.")

    field_ids = data.get("field_ids")

    if not isinstance(field_ids, list):
        return json_error("ساختار ترتیب فیلدها معتبر نیست.")

    if any(type(item) is not int for item in field_ids):
        return json_error("شناسه یکی از فیلدها معتبر نیست.")

    if len(field_ids) != len(set(field_ids)):
        return json_error("شناسه تکراری وجود دارد.")

    with transaction.atomic():

        current_ids = set(
            dynamic_form.fields.values_list(
                "id",
                flat=True
            )
        )

        if current_ids != set(field_ids):
            return json_error(
                "فهرست فیلدها تغییر کرده است. صفحه را تازه‌سازی کنید."
            )

        fields = list(
            dynamic_form.fields.filter(
                id__in=field_ids
            )
        )

        fields_map = {
            item.pk: item
            for item in fields
        }

        for position, field_id in enumerate(field_ids, start=1):
            fields_map[field_id].position = position

        FormField.objects.bulk_update(
            fields,
            ["position"]
        )

    return json_success("ترتیب فیلدها ذخیره شد.")


# ============================================================
# CREATE OPTION
# ============================================================

@form_manager_required
@require_POST
def option_create(request, pk, field_id):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    field = get_object_or_404(
        FormField,
        pk=field_id,
        form=dynamic_form
    )

    if not field.has_options:
        return json_error("این فیلد قابلیت داشتن گزینه ندارد.")

    data = json_body(request)

    if data is None:
        return json_error("اطلاعات ارسال‌شده معتبر نیست.")

    label = str(data.get("label", "")).strip()

    value = str(data.get("value", "")).strip()

    if not label:
        return json_error("عنوان گزینه الزامی است.")

    if not value:
        value = f"option_{uuid.uuid4().hex[:12]}"

    last_option = field.options.order_by(
        "-position"
    ).first()

    position = last_option.position + 1 if last_option else 1

    option = FormOption(
        field=field,
        label=label,
        value=value,
        position=position,
    )

    try:

        option.full_clean()
        option.save()

    except (ValidationError, IntegrityError) as exc:
        return json_error(str(exc))

    return json_success(
        "گزینه اضافه شد.",
        option_id=option.pk,
    )


# ============================================================
# UPDATE OPTION
# ============================================================

@form_manager_required
@require_POST
def option_update(request, pk, field_id, option_id):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    field = get_object_or_404(
        FormField,
        pk=field_id,
        form=dynamic_form
    )

    option = get_object_or_404(
        FormOption,
        pk=option_id,
        field=field
    )

    data = json_body(request)

    if data is None:
        return json_error("اطلاعات ارسال‌شده معتبر نیست.")

    label = str(data.get("label", "")).strip()
    value = str(data.get("value", "")).strip()

    if not label or not value:
        return json_error("عنوان و مقدار گزینه الزامی است.")

    option.label = label
    option.value = value

    try:

        option.full_clean()
        option.save()

    except (ValidationError, IntegrityError) as exc:
        return json_error(str(exc))

    return json_success("گزینه ویرایش شد.")


# ============================================================
# DELETE OPTION
# ============================================================

@form_manager_required
@require_POST
def option_delete(request, pk, field_id, option_id):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    field = get_object_or_404(
        FormField,
        pk=field_id,
        form=dynamic_form
    )

    option = get_object_or_404(
        FormOption,
        pk=option_id,
        field=field
    )

    option.delete()

    return json_success("گزینه حذف شد.")



# ============================================================
# FORM SETTINGS
# ============================================================

@form_manager_required
def form_settings(request, pk):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    if request.method == "POST":

        form = DynamicFormSettingsForm(
            request.POST,
            instance=dynamic_form
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "تنظیمات فرم با موفقیت ذخیره شد."
            )

            return redirect(
                "formbuilder:settings",
                pk=pk
            )

    else:

        form = DynamicFormSettingsForm(
            instance=dynamic_form
        )

    return render(
        request,
        "formbuilder/form_settings.html",
        {
            "dynamic_form": dynamic_form,
            "form": form,
        }
    )


# ============================================================
# FORM STATUS
# انتشار، غیرفعال‌سازی و بازگشت به پیش‌نویس
# ============================================================

@form_manager_required
@require_POST
def form_status_action(request, pk):

    dynamic_form = get_object_or_404(
        DynamicForm,
        pk=pk
    )

    action = request.POST.get("action")

    if action == "publish":

        input_fields = dynamic_form.fields.filter(
            is_active=True
        ).exclude(
            field_type__in=[
                FormField.FieldType.HEADING,
                FormField.FieldType.DESCRIPTION,
                FormField.FieldType.DIVIDER,
            ]
        )

        if not input_fields.exists():

            messages.error(
                request,
                "برای انتشار فرم باید حداقل یک فیلد ورودی فعال داشته باشید."
            )

            return redirect(
                "formbuilder:settings",
                pk=pk
            )

        # فیلدهای انتخابی باید حداقل یک گزینه فعال داشته باشند.
        for field in input_fields:

            if field.has_options:

                if not field.options.filter(
                    is_active=True
                ).exists():

                    messages.error(
                        request,
                        f"فیلد «{field.label}» حداقل به یک گزینه فعال نیاز دارد."
                    )

                    return redirect(
                        "formbuilder:settings",
                        pk=pk
                    )

        try:

            dynamic_form.clean()

        except ValidationError as exc:

            messages.error(
                request,
                "; ".join(exc.messages)
            )

            return redirect(
                "formbuilder:settings",
                pk=pk
            )

        dynamic_form.status = DynamicForm.Status.PUBLISHED

        dynamic_form.save()

        messages.success(
            request,
            "فرم با موفقیت منتشر شد."
        )

    elif action == "disable":

        dynamic_form.status = DynamicForm.Status.DISABLED

        dynamic_form.save()

        messages.success(
            request,
            "فرم غیرفعال شد."
        )

    elif action == "draft":

        dynamic_form.status = DynamicForm.Status.DRAFT

        dynamic_form.save()

        messages.success(
            request,
            "فرم به پیش‌نویس منتقل شد."
        )

    else:

        messages.error(
            request,
            "عملیات درخواستی معتبر نیست."
        )

    return redirect(
        "formbuilder:settings",
        pk=pk
    )
