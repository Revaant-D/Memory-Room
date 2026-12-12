"""Settings for Memory Room.

Everything Django needs to know about this project is in this one file.
Settings reference: https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import os
import sys
from pathlib import Path

from config.deploy import allowed_hosts, csrf_trusted_origins, https_settings
from config.paths import env_path
from config.secret import load_secret_key

# The project folder: the one that holds manage.py.
BASE_DIR = Path(__file__).resolve().parent.parent


# --- Security -------------------------------------------------------------

# Never written in this file. See config/secret.py for where it comes from.
SECRET_KEY = load_secret_key(BASE_DIR)

# Debug mode shows detailed error pages. It is on unless DJANGO_DEBUG is set
# to something other than "1". A deployed site must set DJANGO_DEBUG=0.
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# The host names this site answers to, comma-separated in DJANGO_ALLOWED_HOSTS.
# While DEBUG is on, Django accepts localhost without listing it here.
ALLOWED_HOSTS = allowed_hosts(os.environ)

# A deployed site behind HTTPS (the hosted demo) also sets these; see config/deploy.py.
CSRF_TRUSTED_ORIGINS = csrf_trusted_origins(os.environ)
globals().update(https_settings(os.environ))


# --- Apps -----------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # This project's own apps
    "accounts",  # the user, sign-up, login, logout
    "places",  # places, versions, memories, placements, AI jobs
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # templates/ holds base.html, the frame every page shares.
        # Each app's own pages are in its own templates/ folder (APP_DIRS).
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Database -------------------------------------------------------------

# SQLite: the whole database is the one file db.sqlite3 (git-ignored).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        # AI jobs write from a background thread while pages read. WAL lets
        # readers and one writer work at once; IMMEDIATE takes the write lock
        # at the start of a transaction, and the timeout waits for it instead
        # of failing with "database is locked".
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL;",
        },
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Accounts -------------------------------------------------------------

# Use our own user class (accounts/models.py) instead of Django's stock one.
# This must be set before the first migration and cannot easily change after.
AUTH_USER_MODEL = "accounts.User"

# The rules a new password must pass.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# These are URL names, defined in accounts/urls.py and places/urls.py.
LOGIN_URL = "login"  # where a logged-out visitor to a protected page is sent
LOGIN_REDIRECT_URL = "home"  # where a person lands after logging in
LOGOUT_REDIRECT_URL = "home"  # and after logging out

# Real passwords are hashed slowly on purpose, so that a stolen database is
# hard to crack. Tests create many users and do not need that protection, so
# while tests run a fast hasher is used instead. Nothing else differs in tests.
if "test" in sys.argv[1:2]:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


# --- Language and time ----------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Chicago"
USE_I18N = True
USE_TZ = True  # times are stored in UTC and shown in TIME_ZONE


# --- Files ----------------------------------------------------------------

# Static files are the site's own CSS. They live in static/.
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# `collectstatic` gathers them here for a deployed site (git-ignored).
STATIC_ROOT = BASE_DIR / "staticfiles"

# A deployed site (DJANGO_DEBUG=0) serves its static files with WhiteNoise,
# from requirements-deploy.txt; a local run doesn't need it.
if os.environ.get("DJANGO_WHITENOISE") == "1":
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

# Media files are what users upload: room videos and photos. They are saved
# under media/ (git-ignored). Nothing serves /media/ addresses: uploads are
# private, so each one is handed out by a view that checks the owner first.
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"


# --- Upload limits --------------------------------------------------------

# The largest room video the app accepts. A phone filming at 1080p writes
# roughly 130 MB a minute, so 500 MB is about three minutes of video.
# places/validators.py reads this number; the message a person sees uses it too.
MAX_VIDEO_BYTES = int(os.environ.get("MAX_VIDEO_BYTES", 500 * 1024 * 1024))

# A video added as a memory (not a room capture): at most this long and this large.
# Its frames (about one a second, at most VIDEO_FRAMES_MAX, blurred ones skipped)
# are each placed by the AI; the whole video counts as one upload for the hourly limit.
# VIDEO_MEMORIES=0 removes the choice from the form and the API.
VIDEO_MEMORIES = os.environ.get("VIDEO_MEMORIES", "1") == "1"
MAX_MEMORY_VIDEO_BYTES = int(os.environ.get("MAX_MEMORY_VIDEO_BYTES", 100 * 1024 * 1024))
MAX_MEMORY_VIDEO_SECONDS = 30
VIDEO_FRAMES_MAX = 10

# Close-ups of one thing, to build it (CONTRACT build_thing): one video of at most
# MAX_CLOSEUP_VIDEO_SECONDS (any codec OpenCV reads, HEVC included: it is only sampled),
# sampled at CLOSEUP_FRAMES_PER_SECOND (at most CLOSEUP_FRAMES_MAX frames), with up to
# CLOSEUP_WIDE_PHOTOS_MAX wide photos; or CLOSEUP_PHOTOS_MIN to CLOSEUP_PHOTOS_MAX photos.
# One upload for the job limit. The person is never asked to trim: a phone's 110 s 4K
# close-up (835 MB) fits.
MAX_CLOSEUP_VIDEO_SECONDS = 180
MAX_CLOSEUP_VIDEO_BYTES = int(os.environ.get("MAX_CLOSEUP_VIDEO_BYTES", 1024 * 1024 * 1024))
CLOSEUP_WIDE_PHOTOS_MAX = 10
CLOSEUP_FRAMES_PER_SECOND = 2
CLOSEUP_FRAMES_MAX = 40
CLOSEUP_PHOTOS_MIN = 5
CLOSEUP_PHOTOS_MAX = 40

# The largest single photo the app accepts. Phone photos are 2 to 12 MB.
MAX_PHOTO_BYTES = 20 * 1024 * 1024

# The most pixels a photo may have: 64 megapixels is above any phone camera's
# full resolution, and far below what would exhaust memory when decoded.
MAX_PHOTO_PIXELS = 64_000_000

# The most photos accepted in one upload (a room takes about 60–80; the real one used 71).
MAX_PHOTOS_PER_UPLOAD = 80


# --- Room packages and the demo -------------------------------------------

# The made-up sample packages (committed): two versions of one made-up room,
# loaded by `manage.py load_demo`.
DEMO_SAMPLE_PACKAGES = [BASE_DIR / "demo" / "sample-package", BASE_DIR / "demo" / "sample-package-2"]

# Where load_demo looks for the real room's packages. "~" is expanded.
ROOM_PACKAGES_SOURCE = os.environ.get("ROOM_PACKAGES_SOURCE", str(BASE_DIR / "demo" / "packages"))

# The room that floats on the front page (places/landing_room.py): a package folder
# in ROOM_PACKAGES_SOURCE. Its 3D files are served without a login; empty turns it off.
LANDING_ROOM_PACKAGE = os.environ.get("LANDING_ROOM_PACKAGE", "builder-room-2026-12-10-fill")


# --- The AI jobs (places/jobs.py) -------------------------------------------

# "demo" replays stored results of real runs (no account needed); "modal" runs
# the real job on Modal (needs `pip install -r requirements-modal.txt` and the
# MODAL_TOKEN_ID / MODAL_TOKEN_SECRET environment variables).
BUILD_ROOM_LIVE = os.environ.get("BUILD_ROOM_LIVE") == "1"
AI_BACKEND = os.environ.get("AI_BACKEND", "demo").strip().lower()
if AI_BACKEND not in ("demo", "modal"):
    AI_BACKEND = "demo"

# Stored results for the demo backend: <package_id>/<image_sha256>.json.
# Until the submission review, results that embed a room photo live outside
# git, and DEMO_RESULTS_DIR points there ("~" allowed).
DEMO_RESULTS_DIR = env_path("DEMO_RESULTS_DIR", BASE_DIR / "demo" / "results")

# The most AI jobs one person may start in an hour; more get HTTP 429.
AI_JOBS_PER_HOUR = int(os.environ.get("AI_JOBS_PER_HOUR", "20"))

# Jobs run in a background thread. In tests they run inside the request,
# because a thread can't see a TestCase's uncommitted rows.
AI_JOBS_INLINE = "test" in sys.argv[1:2]


# --- Logging --------------------------------------------------------------

# Each AI job's start and end (backend, error code, seconds) go to the console.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {"places.jobs": {"handlers": ["console"], "level": "INFO", "propagate": False}},
}

# The sample photos offered as one-click "Place this photo" tiles. Until the
# submission review they live outside git, and TRY_THESE_DIR points there.
TRY_THESE_DIR = env_path("TRY_THESE_DIR", BASE_DIR / "demo" / "try-these")

# The "Log in as the demo user" button (the user comes from load_demo).
# A deployment that isn't a demo sets DEMO_LOGIN=0.
DEMO_LOGIN = os.environ.get("DEMO_LOGIN", "1") == "1"

# On a public demo every visitor shares the demo user, so with DEMO_PROTECTED=1 its rooms
# and memories can't be renamed, edited or deleted (ultra review 1, U9). Off locally.
DEMO_PROTECTED = os.environ.get("DEMO_PROTECTED", "0") == "1"
DEMO_USERNAME = "demo"
