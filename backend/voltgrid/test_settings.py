"""
Zero-dependency test settings for VoltGrid.
Uses an explicit test-only SECRET_KEY, in-memory SQLite, and LocMemCache.
"""

import os

os.environ.setdefault("SECRET_KEY", "voltgrid-test-only-secret-key-not-for-production")
os.environ.setdefault("DEBUG", "False")
os.environ.setdefault("DB_ENGINE", "django.db.backends.sqlite3")
os.environ.setdefault("DB_NAME", ":memory:")
os.environ.setdefault("REDIS_URL", "")

from .settings import *  # noqa: F401, F403

DEBUG = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "voltgrid-test",
    }
}

REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_CLASSES": [],
}

if not STRIPE_WEBHOOK_SECRET:  # noqa: F405
    STRIPE_WEBHOOK_SECRET = "whsec_test_secret_value"
