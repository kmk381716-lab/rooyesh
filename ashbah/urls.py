from django.urls import path
from . import views, reports, reports

app_name = "ashbah"

urlpatterns = [
    path("", views.home, name="home"),
    path("manager/login/", views.manager_login, name="manager_login"),
    path("manager/logout/", views.manager_logout, name="manager_logout"),
    path("manager/", views.manager_dashboard, name="manager_dashboard"),
    path("manager/members/create/", views.member_create, name="member_create"),
    path("manager/members/<int:member_id>/toggle/", views.member_toggle, name="member_toggle"),
    path("manager/reports/", reports.task_report, name="task_report"),
    path("manager/tasks/create/", views.task_create, name="task_create"),
    path("manager/tasks/<int:task_id>/", views.manager_task_detail, name="manager_task_detail"),
    path("login/", views.member_login, name="member_login"),
    path("logout/", views.member_logout, name="member_logout"),
    path("dashboard/", views.member_dashboard, name="member_dashboard"),
    path("tasks/<int:task_id>/", views.member_task_detail, name="member_task_detail"),
    path("password/change/", views.password_change, name="password_change"),
]
