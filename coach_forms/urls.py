from django.urls import path

from . import views

app_name = "coach_forms"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("new/", views.form_editor, name="create"),
    path("<int:form_id>/edit/", views.form_editor, name="edit"),
    path("<int:form_id>/registrations/", views.registration_list, name="registrations"),
    path("<int:form_id>/export.xlsx", views.export_excel, name="export_excel"),
    path("<int:form_id>/export.pdf", views.export_pdf, name="export_pdf"),
]
