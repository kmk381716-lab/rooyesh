
"""
Django settings for config project.
Prepared for local development and Sakoo Cloud deployment.
"""

import os
from pathlib import Path

import dj_database_url

from django.core.exceptions import ImproperlyConfigured


# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# =========================================================
# ENVIRONMENT HELPERS
# =========================================================

def env_bool(name, default=False):
    value = os.environ.get(name)

    if value is None:
        return default

    return value.strip().lower() in ("true", "1", "yes", "on")


def env_list(name):
    return [
        item.strip()
        for item in os.environ.get(name, "").split(",")
        if item.strip()
    ]


# =========================================================
# SECURITY
# =========================================================

DEBUG = env_bool("DEBUG", default=False)

SECRET_KEY = os.environ.get("SECRET_KEY")

if not SECRET_KEY:

    if DEBUG:
        SECRET_KEY = "django-insecure-local-development-only"

    else:
        raise ImproperlyConfigured(
            "SECRET_KEY environment variable is not set."
        )


# =========================================================
# ALLOWED HOSTS
# =========================================================

DEFAULT_ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",

    # دامنه اصلی کانون
    "kanoonrooyesh.ir",
    "www.kanoonrooyesh.ir",

    # دامنه سکو کلود
    "rooyesh.sakooapps.ir",

    # دامنه‌های عمومی سکو
    ".sakooapps.ir",
    ".sakoocloud.run",

    # دامنه قدیمی Render
    "rooyesh.onrender.com",
]

ALLOWED_HOSTS = list(dict.fromkeys(
    DEFAULT_ALLOWED_HOSTS + env_list("ALLOWED_HOSTS")
))


# در صورت استفاده از Render
RENDER_EXTERNAL_HOSTNAME = os.environ.get(
    "RENDER_EXTERNAL_HOSTNAME"
)

if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)


# =========================================================
# CSRF TRUSTED ORIGINS
# =========================================================

DEFAULT_CSRF_TRUSTED_ORIGINS = [
    "https://kanoonrooyesh.ir",
    "https://www.kanoonrooyesh.ir",

    # دامنه سکو کلود
    "https://rooyesh.sakooapps.ir",
    "https://*.sakooapps.ir",
    "https://*.sakoocloud.run",

    # دامنه قدیمی Render
    "https://rooyesh.onrender.com",
]

CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(
    DEFAULT_CSRF_TRUSTED_ORIGINS
    + env_list("CSRF_TRUSTED_ORIGINS")
))


if RENDER_EXTERNAL_HOSTNAME:

    CSRF_TRUSTED_ORIGINS.append(
        f"https://{RENDER_EXTERNAL_HOSTNAME}"
    )


# =========================================================
# PRODUCTION SECURITY
# =========================================================

if not DEBUG:

    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https",
    )

    SESSION_COOKIE_SECURE = True

    CSRF_COOKIE_SECURE = True

    SECURE_CONTENT_TYPE_NOSNIFF = True


# =========================================================
# APPLICATION DEFINITION
# =========================================================

INSTALLED_APPS = [

    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "ashbah",
    "nested_admin",
    "crispy_forms",
    "crispy_bootstrap5",
    "django_forms_workflows",

    # Main applications
    "home",
    "formbuilder.apps.FormbuilderConfig",
    "coaches",
    "students",
    "finance",
    "coach_forms.apps.CoachFormsConfig",

]


# Crispy Forms Configuration
CRISPY_ALLOWED_TEMPLATE_PACKS = ("bootstrap5",)
CRISPY_TEMPLATE_PACK = "bootstrap5"


# =========================================================
# MIDDLEWARE
# =========================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",

    # Static files
    "whitenoise.middleware.WhiteNoiseMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# =========================================================
# URL CONFIGURATION
# =========================================================

ROOT_URLCONF = "config.urls"


# =========================================================
# TEMPLATES
# =========================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [],

        "APP_DIRS": True,

        "OPTIONS": {
            "libraries": {
                "home_jalali": "home.templatetags.jalali",
            },
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",

            ],
        },
    },
]


# =========================================================
# WSGI / ASGI
# =========================================================

WSGI_APPLICATION = "config.wsgi.application"

ASGI_APPLICATION = "config.asgi.application"


# =========================================================
# DATABASE
# =========================================================

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

if DATABASE_URL:

    # PostgreSQL when connected to Sakoo Cloud
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }

else:

    # SQLite fallback when PostgreSQL is not connected
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# =========================================================
# PASSWORD VALIDATION
# =========================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# =========================================================
# INTERNATIONALIZATION
# =========================================================

LANGUAGE_CODE = "fa"

TIME_ZONE = "Asia/Tehran"

USE_I18N = True

USE_TZ = True


# =========================================================
# STATIC FILES
# =========================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


# =========================================================
# MEDIA FILES
# =========================================================

MEDIA_URL = "/media/"

MEDIA_ROOT = Path(
    os.environ.get(
        "MEDIA_ROOT",
        str(BASE_DIR / "media")
    )
)


# =========================================================
# STORAGE
# =========================================================

# Sakoo Cloud S3-compatible storage
S3_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY", "").strip()
S3_SECRET_KEY = os.environ.get("S3_SECRET_KEY", "").strip()
S3_BUCKET = os.environ.get("S3_BUCKET", "").strip()

S3_ENDPOINT_URL = os.environ.get(
    "S3_ENDPOINT_URL",
    "https://s3.sakoostorage.ir",
).strip()

S3_REGION = os.environ.get(
    "S3_REGION",
    "ir-thr-1",
).strip()

# S3 storage is disabled by default for local development.
# Set USE_S3_STORAGE=True in Sakoo Cloud environment variables.
USE_S3_STORAGE = env_bool(
    "USE_S3_STORAGE",
    default=False,
)

if USE_S3_STORAGE:
    missing_s3_settings = [
        name
        for name, value in (
            ("S3_ACCESS_KEY", S3_ACCESS_KEY),
            ("S3_SECRET_KEY", S3_SECRET_KEY),
            ("S3_BUCKET", S3_BUCKET),
        )
        if not value
    ]

    if missing_s3_settings:
        raise ImproperlyConfigured(
            "Missing S3 environment variables: "
            + ", ".join(missing_s3_settings)
        )

    DEFAULT_STORAGE = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "access_key": S3_ACCESS_KEY,
            "secret_key": S3_SECRET_KEY,
            "bucket_name": S3_BUCKET,
            "endpoint_url": S3_ENDPOINT_URL,
            "region_name": S3_REGION,
            "addressing_style": "path",
            "querystring_auth": True,
            "file_overwrite": False,
        },
    }

else:
    DEFAULT_STORAGE = {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    }

STORAGES = {
    # Uploaded media files
    "default": DEFAULT_STORAGE,

    # Keep static files on WhiteNoise
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}


# =========================================================
# EMAIL
# =========================================================

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
)


# =========================================================
# DEFAULT PRIMARY KEY
# =========================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

FORMS_WORKFLOWS = {
    "SITE_NAME": "کانون فرهنگی تربیتی رویش",
}
