"""Safe, isolated defaults for pytest; production continues to use config.settings."""
import os

os.environ["DJANGO_DEBUG"] = "True"
os.environ["DJANGO_SECRET_KEY"] = "pytest-only-not-for-deployment"

from .settings import *  # noqa: F403,E402

if os.getenv("TEST_DB_ENGINE", "sqlite").lower() != "postgres":
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "gholami-tests"}}
AXES_ENABLED = False
