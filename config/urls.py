
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.urls import include, path, re_path

urlpatterns = [
    path("admin/", admin.site.urls),

    re_path(r'^_nested_admin/', include('nested_admin.urls')),
    path('forms/', include('django_forms_workflows.urls')),

    path("", include("home.urls")),
    path("coaches/", include("coaches.urls")),
    path("students/", include("students.urls")),
    path("finance/", include("finance.urls")),
    path("coach/forms/", include("coach_forms.urls")),
    path("forms/", include("formbuilder.urls")),
    path("ashbah/", include("ashbah.urls")),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
