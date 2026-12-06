"""
Django settings for VoltGrid electronics e-commerce platform.
"""

import os
import sys
from pathlib import Path
from datetime import timedelta
from urllib.parse import urlsplit
from django.core.exceptions import ImproperlyConfigured
import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False)
)

_env_override = os.getenv('VOLTGRID_ENV_FILE')
env_file = Path(_env_override) if _env_override else (BASE_DIR / '.env')
if _env_override != '' and env_file.is_file():
    env.read_env(env_file)

SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "The SECRET_KEY environment variable is required and must not be empty."
    )

DEBUG = os.getenv("DEBUG", "False").lower() == "true"
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])
RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',

    # Third party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'django_filters',
    'corsheaders',

    # Local apps
    'accounts.apps.AccountsConfig',
    'catalog.apps.CatalogConfig',
    'cart.apps.CartConfig',
    'orders.apps.OrdersConfig',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'voltgrid.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'voltgrid.wsgi.application'

# Database
# Supports SQLite (local zero-dependency default), DATABASE_URL (Neon/Render),
# PostgreSQL URI in DB_HOST, or split DB_* variables.
def _build_database_config(env_reader):
    database_url = env_reader('DATABASE_URL', default='').strip()
    raw_host = env_reader('DB_HOST', default='').strip()

    if database_url:
        db_cfg = env_reader.db_url_config(database_url)
    elif raw_host.startswith(('postgres://', 'postgresql://')):
        db_cfg = env_reader.db_url_config(raw_host)
    else:
        explicit_engine = env_reader('DB_ENGINE', default='').strip()
        if not explicit_engine:
            has_pg_hints = any([
                raw_host,
                env_reader('DB_USER', default='').strip(),
                env_reader('DB_PASSWORD', default='').strip(),
            ])
            explicit_engine = (
                'django.db.backends.postgresql'
                if has_pg_hints
                else 'django.db.backends.sqlite3'
            )

        if explicit_engine == 'django.db.backends.sqlite3':
            raw_name = env_reader('DB_NAME', default=str(BASE_DIR / 'db.sqlite3')).strip()
            if raw_name != ':memory:' and not Path(raw_name).is_absolute():
                raw_name = str(BASE_DIR / raw_name)
            return {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': raw_name,
            }

        db_cfg = {
            'ENGINE': explicit_engine,
            'NAME': env_reader('DB_NAME', default='voltgrid'),
            'USER': env_reader('DB_USER', default='postgres'),
            'PASSWORD': env_reader('DB_PASSWORD', default=''),
            'HOST': raw_host or '127.0.0.1',
            'PORT': env_reader('DB_PORT', default='5432'),
        }

    host_value = db_cfg.get('HOST', '') or ''
    if not db_cfg.get('PORT'):
        db_cfg['PORT'] = env_reader('DB_PORT', default='5432')

    options = dict(db_cfg.get('OPTIONS') or {})
    explicit_sslmode = env_reader('DB_SSLMODE', default='').strip()
    if explicit_sslmode:
        options['sslmode'] = explicit_sslmode
    elif 'neon.tech' in host_value and 'sslmode' not in options:
        options['sslmode'] = 'require'
    if options:
        db_cfg['OPTIONS'] = options

    is_pooled_neon = '-pooler.' in host_value or host_value.endswith('-pooler')
    default_conn_max_age = 0 if is_pooled_neon else 60
    db_cfg['CONN_MAX_AGE'] = env_reader.int('DB_CONN_MAX_AGE', default=default_conn_max_age)
    db_cfg['CONN_HEALTH_CHECKS'] = env_reader.bool('DB_CONN_HEALTH_CHECKS', default=True)
    db_cfg['DISABLE_SERVER_SIDE_CURSORS'] = env_reader.bool(
        'DB_DISABLE_SERVER_SIDE_CURSORS',
        default=is_pooled_neon,
    )
    return db_cfg


DATABASES = {
    'default': _build_database_config(env),
}

REDIS_URL = os.getenv('REDIS_URL', '').strip()
CACHES = {
    'default': (
        {'BACKEND': 'django.core.cache.backends.redis.RedisCache', 'LOCATION': REDIS_URL}
        if REDIS_URL
        else {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'voltgrid-local'}
    )
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
SERVE_MEDIA_FILES = env.bool('SERVE_MEDIA_FILES', default=True)
AUTO_SEED_EMPTY_DB = env.bool('AUTO_SEED_EMPTY_DB', default=True)
AUTO_SEED_PRODUCT_COUNT = env.int('AUTO_SEED_PRODUCT_COUNT', default=20)

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 12,
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
        'rest_framework.throttling.ScopedRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '120/minute',
        'user': '300/minute',
        'auth': '5/minute',
        'checkout': '30/minute',
    }
}

DRF_NUM_PROXIES = env.int('DRF_NUM_PROXIES', default=0)
if DRF_NUM_PROXIES > 0:
    REST_FRAMEWORK['NUM_PROXIES'] = DRF_NUM_PROXIES

if 'test' in sys.argv:
    # Disable throttles and ensure isolated in-memory caching in automated test suites
    REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []
    CACHES['default'] = {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'voltgrid-test'}

# SimpleJWT configuration
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

# Frontend URL
FRONTEND_URL = env('FRONTEND_URL', default='http://localhost:5173').strip().rstrip('/')


def _normalize_origin(raw_url):
    parsed = urlsplit((raw_url or '').strip().rstrip('/'))
    if parsed.scheme in ('http', 'https') and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return (raw_url or '').strip().rstrip('/')


# CORS & CSRF Origins
_raw_cors_origins = env.list('CORS_ALLOWED_ORIGINS', default=[
    'http://localhost:5173',
    'http://127.0.0.1:5173',
])
CORS_ALLOWED_ORIGINS = list(dict.fromkeys(
    origin for origin in (_normalize_origin(o) for o in _raw_cors_origins) if origin
))
_frontend_origin = _normalize_origin(FRONTEND_URL)
if _frontend_origin and _frontend_origin not in CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS.append(_frontend_origin)

CORS_ALLOWED_ORIGIN_REGEXES = env.list('CORS_ALLOWED_ORIGIN_REGEXES', default=[])
if env.bool('CORS_ALLOW_VERCEL_PREVIEWS', default=False):
    CORS_ALLOWED_ORIGIN_REGEXES.append(r'^https://[a-zA-Z0-9-]+\.vercel\.app$')

CORS_ALLOW_CREDENTIALS = True

_raw_csrf_origins = env.list('CSRF_TRUSTED_ORIGINS', default=[])
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(
    origin for origin in (_normalize_origin(o) for o in _raw_csrf_origins) if origin
))
RENDER_EXTERNAL_URL = os.environ.get('RENDER_EXTERNAL_URL')
if RENDER_EXTERNAL_URL:
    _render_origin = _normalize_origin(RENDER_EXTERNAL_URL)
    if _render_origin and _render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_render_origin)

# Stripe Configuration
STRIPE_PUBLIC_KEY = env('STRIPE_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = env('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = env('STRIPE_WEBHOOK_SECRET', default='')
STRIPE_ALLOW_SIMULATION = env.bool('STRIPE_ALLOW_SIMULATION', default=False)

# Security Hardening Headers
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
REFERRER_POLICY = 'same-origin'
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
USE_X_FORWARDED_HOST = env.bool('USE_X_FORWARDED_HOST', default=False)

if not DEBUG and 'test' not in sys.argv:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=bool(RENDER_EXTERNAL_HOSTNAME))
    SESSION_COOKIE_SECURE = env.bool('SESSION_COOKIE_SECURE', default=SECURE_SSL_REDIRECT)
    CSRF_COOKIE_SECURE = env.bool('CSRF_COOKIE_SECURE', default=SECURE_SSL_REDIRECT)
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Structured Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'loggers': {
        'orders': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'accounts': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
