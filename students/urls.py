from django.urls import path

from . import views


app_name = "students"


urlpatterns = [

    path(
        "",
        views.student_list,
        name="list"
    ),

    path(
        "create/",
        views.student_create,
        name="create"
    ),

    path(
        "delete/<int:student_id>/",
        views.student_delete,
        name="student_delete"
    ),

    path(
        "<int:student_id>/",
        views.student_detail,
        name="detail"
    ),

    path(
        "attendance/create/",
        views.attendance_create,
        name="attendance_create"
    ),

    path(
        "<int:student_id>/delete/",
        views.student_delete,
        name="delete"
    ),

    path(
        "groups/",
        views.group_management,
        name="group_management"
    ),

    path(
        "groups/create/",
        views.group_create,
        name="group_create"
    ),

    path(
        "groups/<int:group_id>/edit/",
        views.group_edit,
        name="group_edit"
    ),

    path(
        "groups/<int:group_id>/toggle/",
        views.group_toggle,
        name="group_toggle"
    ),
    path(
        "all/",
        views.all_students,
        name="all_students"
    ),

    path(
        "counseling/create/",
        views.counseling_session_create,
        name="counseling_session_create"
    ),
    path(
        "counseling/",
        views.counseling_session_list,
        name="counseling_session_list"
    ),

    path(
        "counseling/create/",
        views.counseling_session_create,
        name="counseling_session_create"
    ),

    path(
        "counseling/<int:session_id>/",
        views.counseling_session_detail,
        name="counseling_session_detail"
    ),
    path(
        "<int:student_id>/note/update/",
        views.student_note_update,
        name="student_note_update"
    ),
    path(
        "<int:student_id>/edit/",
        views.student_update,
        name="student_edit"
    ),
    path(
        "<int:student_id>/portal-account/create/",
        views.student_portal_account_create,
        name="portal_account_create"
    ),
    path(
        "<int:student_id>/portal-account/reset-password/",
        views.student_portal_account_reset_password,
        name="portal_account_reset_password"
    ),
    # ==================================================
    # STUDENT PORTAL
    # ==================================================

    path(
        "portal/login/",
        views.student_portal_login,
        name="portal_login"
    ),

    path(
        "portal/change-password/",
        views.student_portal_change_password,
        name="portal_change_password"
    ),

    path(
        "portal/",
        views.student_portal_dashboard,
        name="portal_dashboard"
    ),

    path(
        "portal/logout/",
        views.student_portal_logout,
        name="portal_logout"
    ),
]