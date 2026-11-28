
from django.urls import path

from . import views


app_name = "formbuilder"


urlpatterns = [

    # داشبورد
    path(
        "manager/",
        views.form_dashboard,
        name="dashboard"
    ),

    # ایجاد فرم
    path(
        "manager/create/",
        views.form_create,
        name="create"
    ),

    # محیط طراحی
    path(
        "manager/<int:pk>/builder/",
        views.form_builder,
        name="builder"
    ),

    # ایجاد فیلد
    path(
        "api/forms/<int:pk>/fields/create/",
        views.field_create,
        name="field_create"
    ),

    # ویرایش فیلد
    path(
        "api/forms/<int:pk>/fields/<int:field_id>/update/",
        views.field_update,
        name="field_update"
    ),

    # حذف فیلد
    path(
        "api/forms/<int:pk>/fields/<int:field_id>/delete/",
        views.field_delete,
        name="field_delete"
    ),

    # تغییر ترتیب فیلدها
    path(
        "api/forms/<int:pk>/fields/reorder/",
        views.field_reorder,
        name="field_reorder"
    ),

    # ایجاد گزینه
    path(
        "api/forms/<int:pk>/fields/<int:field_id>/options/create/",
        views.option_create,
        name="option_create"
    ),

    # ویرایش گزینه
    path(
        "api/forms/<int:pk>/fields/<int:field_id>/options/<int:option_id>/update/",
        views.option_update,
        name="option_update"
    ),

    # حذف گزینه
    path(
        "api/forms/<int:pk>/fields/<int:field_id>/options/<int:option_id>/delete/",
        views.option_delete,
        name="option_delete"
    ),

    # تنظیمات فرم
    path(
        "manager/<int:pk>/settings/",
        views.form_settings,
        name="settings"
    ),

    # تغییر وضعیت فرم
    path(
        "manager/<int:pk>/status/",
        views.form_status_action,
        name="status_action"
    ),


]
