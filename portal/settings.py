"""
IÉSEG Visiting Expenses: how Django is wired.

Same base plate as the Saturday Crumb bakery. No secret is written in this
file: on your laptop the secrets come from the .env file, on Render from the
Environment page. That is why this file can go to GitHub.
"""
import os
import re
import sys
import warnings
from pathlib import Path
from urllib.parse import quote

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")  # your laptop only: Render has no .env file

# ---------- Safety switches ----------
# DEBUG=1 in .env shows detailed error pages: on your laptop only, never online
DEBUG = os.environ.get("DEBUG") == "1"

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("SECRET_KEY is missing. On Render, add it on the Environment page.")
    SECRET_KEY = "laptop-only-key-not-secret"

# The addresses this site answers to
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
CSRF_TRUSTED_ORIGINS = []
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")  # Render fills this in by itself
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# ---------- The building blocks ----------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "filestore",  # block: keeps receipts inside the database
    "claims",     # the expense claims: professors, the FAO, the rules
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # serves css, js and fonts online
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "portal.urls"
WSGI_APPLICATION = "portal.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "claims.roles.role_context",  # tells every page who is looking
            ],
        },
    },
]

# ---------- The database ----------
# DATABASE_URL: the Session pooler address from Supabase (Connect button), pasted as it is.
# DATABASE_PASSWORD: your database password, on its own line. It replaces [YOUR-PASSWORD].
# No DATABASE_URL at all? Django uses a small file on your laptop (db.sqlite3) instead.
database_url = os.environ.get("DATABASE_URL", "").strip()
placeholder = re.compile(r"\[YOUR-[A-Z-]*PASSWORD\]")
if placeholder.search(database_url):
    password = os.environ.get("DATABASE_PASSWORD", "")
    if not password:
        raise ImproperlyConfigured("DATABASE_PASSWORD is missing: add your database password to .env.")
    database_url = placeholder.sub(quote(password, safe=""), database_url)
if not database_url:
    if RENDER_HOST:
        raise ImproperlyConfigured("DATABASE_URL is missing. On Render, add it on the Environment page.")
    database_url = f"sqlite:///{BASE_DIR / 'db.sqlite3'}"

DATABASES = {
    "default": dj_database_url.parse(
        database_url,
        conn_max_age=0 if DEBUG else 60,
        conn_health_checks=True,
    )
}

# ---------- Who can log in ----------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "login"          # where a locked page sends people who are not logged in
LOGIN_REDIRECT_URL = "home"  # after logging in: home sends each role to its own door
LOGOUT_REDIRECT_URL = "login"

# ---------- Language and time ----------
LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True

# ---------- css, js and fonts ----------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"  # collectstatic gathers everything here, for Render
WHITENOISE_MANIFEST_STRICT = False  # a wrong file name gives a broken picture, not a crash
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------- Receipts (block: filestore) ----------
# Where the photos and PDFs of receipts are kept. Three choices in .env:
#   RECEIPTS_STORAGE=database  (default) inside your Supabase database: nothing to set up,
#                               and it survives Render's restarts
#   RECEIPTS_STORAGE=supabase  in a Supabase Storage bucket (needs the four SUPABASE_S3_ lines)
#   RECEIPTS_STORAGE=local     in a folder on your laptop (laptop only: Render forgets it)
RECEIPTS_STORAGE = os.environ.get("RECEIPTS_STORAGE", "database").strip().lower() or "database"
RECEIPT_MAX_MB = 10            # bigger files are refused
RECEIPT_RETENTION_DAYS = int(os.environ.get("RECEIPT_RETENTION_DAYS", "90"))  # after reimbursement
MEDIA_ROOT = BASE_DIR / "media"  # only used by RECEIPTS_STORAGE=local

if RECEIPTS_STORAGE == "database":
    receipts_backend = {"BACKEND": "filestore.storage.DatabaseStorage"}
elif RECEIPTS_STORAGE == "local":
    if RENDER_HOST:
        raise ImproperlyConfigured(
            "RECEIPTS_STORAGE=local loses every receipt when Render restarts. Use database or supabase."
        )
    receipts_backend = {"BACKEND": "django.core.files.storage.FileSystemStorage",
                        "OPTIONS": {"location": MEDIA_ROOT / "receipts", "base_url": "/no-public-url/"}}
elif RECEIPTS_STORAGE == "supabase":
    # Supabase Storage speaks the S3 protocol. Project Settings, Storage, S3 Configuration:
    # copy the endpoint and the region, then create an access key (id and secret).
    os.environ.setdefault("AWS_REQUEST_CHECKSUM_CALCULATION", "when_required")
    os.environ.setdefault("AWS_RESPONSE_CHECKSUM_VALIDATION", "when_required")
    from botocore.config import Config

    needed = ["SUPABASE_S3_ENDPOINT", "SUPABASE_S3_REGION", "SUPABASE_S3_ACCESS_KEY_ID",
              "SUPABASE_S3_SECRET_ACCESS_KEY"]
    missing = [name for name in needed if not os.environ.get(name, "").strip()]
    if missing:
        raise ImproperlyConfigured("RECEIPTS_STORAGE=supabase needs: " + ", ".join(missing))
    receipts_backend = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "endpoint_url": os.environ["SUPABASE_S3_ENDPOINT"].strip(),
            "region_name": os.environ["SUPABASE_S3_REGION"].strip(),
            "access_key": os.environ["SUPABASE_S3_ACCESS_KEY_ID"].strip(),
            "secret_key": os.environ["SUPABASE_S3_SECRET_ACCESS_KEY"].strip(),
            "bucket_name": os.environ.get("SUPABASE_S3_BUCKET", "receipts").strip() or "receipts",
            "client_config": Config(
                s3={"addressing_style": "path"},
                signature_version="s3v4",
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
            "default_acl": None,
            "file_overwrite": False,
            "querystring_auth": True,
            "querystring_expire": 300,
        },
    }
else:
    raise ImproperlyConfigured("RECEIPTS_STORAGE must be database, supabase or local.")

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    "receipts": receipts_backend,
}
if sys.argv[1:2] == ["test"]:  # python manage.py test: no need to run collectstatic first
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}
    warnings.filterwarnings("ignore", message="No directory at")  # staticfiles/ appears with collectstatic

# ---------- Reading receipts (block: OCR with Groq) ----------
# A free key from console.groq.com. Empty: the app still works, people type the amounts.
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b").strip()
GROQ_BASE_URL = os.environ.get("GROQ_BASE_URL", "").strip() or None  # tests only
OCR_TIMEOUT_SECONDS = 40

# ---------- Messages to people (nice to have) ----------
# Render's free plan blocks e-mail, so the app writes its e-mails to an Outbox page.
FAO_EMAIL = os.environ.get("FAO_EMAIL", "fao@example.org").strip()

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"claims": {"handlers": ["console"], "level": "INFO"}},
}
