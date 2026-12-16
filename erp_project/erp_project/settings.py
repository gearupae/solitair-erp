"""
Django settings for ERP Project.
"""

from decimal import Decimal
from pathlib import Path
from decouple import config, Csv
import os


def _openai_gpt54_mini_tokens_per_aed(input_ratio=Decimal('0.80')):
    """OpenAI Standard API tokens per 1 AED (gpt-5.4-mini, 80/20 in/out blend by default)."""
    usd_per_aed = Decimal('1') / Decimal('3.6725')  # CBUAE USD/AED peg
    input_usd_per_m = Decimal('0.75')
    output_usd_per_m = Decimal('4.50')
    output_ratio = Decimal('1') - input_ratio
    blended_usd_per_m = input_ratio * input_usd_per_m + output_ratio * output_usd_per_m
    return int(usd_per_aed / blended_usd_per_m * 1_000_000)

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-this-in-production-key-123456789')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config('DEBUG', default=True, cast=bool)

# Main menu modules to hide temporarily (permission module codes).
# Override in .env, e.g. NAV_HIDDEN_MODULES=property or leave empty to show all.
_nav_hidden_raw = config('NAV_HIDDEN_MODULES', default='property')
NAV_HIDDEN_MODULES = frozenset(
    code.strip() for code in _nav_hidden_raw.split(',') if code.strip()
)

# Minimal nav: only Purchase + HR core (employees, departments, designations).
# Set APP_MINIMAL_NAV=false in .env to restore the full menu.
APP_MINIMAL_NAV = config('APP_MINIMAL_NAV', default=True, cast=bool)

# OpenAI (inventory AI forecasting) — env takes precedence over DB-stored key
OPENAI_API_KEY = config('OPENAI_API_KEY', default='')
OPENAI_MODEL = config('OPENAI_MODEL', default='gpt-5.4-mini')
OPENAI_REASONING_EFFORT = config('OPENAI_REASONING_EFFORT', default='none')
OPENAI_VENDOR_QUOTE_MODEL = config('OPENAI_VENDOR_QUOTE_MODEL', default='')
OPENAI_VENDOR_QUOTE_EXTRACT_MODEL = config('OPENAI_VENDOR_QUOTE_EXTRACT_MODEL', default='gpt-5.4-mini')
OPENAI_VENDOR_QUOTE_REASON_MODEL = config('OPENAI_VENDOR_QUOTE_REASON_MODEL', default='gpt-5.4-mini')
OPENAI_CEO_MODEL = config('OPENAI_CEO_MODEL', default='gpt-5.4-mini')

# Stripe — AI credit recharge (keys in .env only, never commit live keys)
STRIPE_SECRET_KEY = config('STRIPE_SECRET_KEY', default='')
STRIPE_PUBLISHABLE_KEY = config('STRIPE_PUBLISHABLE_KEY', default='')
STRIPE_WEBHOOK_SECRET = config('STRIPE_WEBHOOK_SECRET', default='')
STRIPE_AI_PRODUCT_ID = config('STRIPE_AI_PRODUCT_ID', default='')
# gpt-5.4-mini Standard API ($0.75/$4.50 per 1M in/out) → ~181.5k tokens/AED; ERP grants half.
_OPENAI_TOKENS_PER_AED_DEFAULT = _openai_gpt54_mini_tokens_per_aed()
OPENAI_TOKENS_PER_AED_REFERENCE = config(
    'OPENAI_TOKENS_PER_AED_REFERENCE',
    default=_OPENAI_TOKENS_PER_AED_DEFAULT,
    cast=int,
)
AI_TOKENS_PER_CURRENCY_UNIT = config(
    'AI_TOKENS_PER_CURRENCY_UNIT',
    default=int(OPENAI_TOKENS_PER_AED_REFERENCE * 0.5),
    cast=int,
)
AI_RECHARGE_MIN_AMOUNT = config('AI_RECHARGE_MIN_AMOUNT', default='5')
AI_USD_TO_AED = config('AI_USD_TO_AED', default='3.6725')

ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='localhost,127.0.0.1,178.105.89.41,solitair.telldb.com,www.solitair.telldb.com',
    cast=Csv(),
)

# CSRF — include both http and https if the site is reachable on either (e.g. before TLS).
# Override in .env if needed: CSRF_TRUSTED_ORIGINS=https://yourdomain.com
CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default=(
        'http://127.0.0.1:8001,http://localhost:8001,'
        'http://178.105.89.41,https://178.105.89.41,'
        'http://solitair.telldb.com,https://solitair.telldb.com,'
        'http://www.solitair.telldb.com,https://www.solitair.telldb.com'
    ),
    cast=Csv(),
)

# Cloudflare terminates HTTPS. Nginx forwards the request over HTTP and sets
# X-Forwarded-Proto. Trust that header so CSRF checks the https origin and
# the session cookie is kept on the secure site.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Estimates with scope-of-work can POST 100+ line rows (Django default limit is 1000 fields).
DATA_UPLOAD_MAX_NUMBER_FIELDS = config('DATA_UPLOAD_MAX_NUMBER_FIELDS', default=20000, cast=int)
# Camera / document uploads (nginx client_max_body_size must match or exceed this).
DATA_UPLOAD_MAX_MEMORY_SIZE = config('DATA_UPLOAD_MAX_MEMORY_SIZE', default=25 * 1024 * 1024, cast=int)
FILE_UPLOAD_MAX_MEMORY_SIZE = config('FILE_UPLOAD_MAX_MEMORY_SIZE', default=25 * 1024 * 1024, cast=int)

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    
    # Third party apps
    'crispy_forms',
    'crispy_bootstrap5',
    'django_filters',
    'widget_tweaks',
    
    # Local apps
    'apps.core',
    'apps.settings_app',
    'apps.service_request',
    'apps.crm',
    'apps.sales',
    'apps.purchase',
    'apps.inventory',
    'apps.stock_take',
    'apps.scan_api',
    'apps.finance',
    'apps.projects',
    'apps.hr',
    'apps.recruitment',
    'apps.documents',
    'apps.assets',
    'apps.property',
    'apps.contracts',
    'apps.fleet',
    'apps.advances',
    'apps.reports',
    'apps.support',
    'apps.operations',
    'apps.mes',
    'apps.oracle_mock',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.core.middleware.AuditMiddleware',
    'apps.core.middleware.MinimalNavMiddleware',
    'apps.core.middleware.PurchaseFeatureMiddleware',
]

ROOT_URLCONF = 'erp_project.urls'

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
                'django.template.context_processors.csrf',
                'apps.core.context_processors.global_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'erp_project.wsgi.application'

# Database
# PostgreSQL (recommended for production). Set DB_ENGINE=sqlite for local dev.
DATABASE_ENGINE = config('DB_ENGINE', default='postgresql')

if DATABASE_ENGINE == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('DB_NAME', default='erp_db'),
            'USER': config('DB_USER', default='postgres'),
            'PASSWORD': config('DB_PASSWORD', default='postgres'),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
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
TIME_ZONE = 'Asia/Dubai'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_CSS_VERSION = '20250602b'

# Media files
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'

# Login URLs
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'

# Session settings
SESSION_COOKIE_AGE = 28800  # 8 hours
SESSION_SAVE_EVERY_REQUEST = True

# Messages
from django.contrib.messages import constants as messages
MESSAGE_TAGS = {
    messages.DEBUG: 'secondary',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}

# Number Series Configuration
# JOURNAL uses entry date year for fiscal integrity (DOC-2024-0001 for 2024 entries)
NUMBER_SERIES = {
    'CUSTOMER': {'prefix': 'CUST', 'padding': 4},
    'LEAD': {'prefix': 'LEAD', 'padding': 4},
    'VENDOR': {'prefix': 'VEND', 'padding': 4},
    'ESTIMATE': {'prefix': 'QUO', 'padding': 4},
    'INVOICE': {'prefix': 'INV', 'padding': 4},
    'PURCHASE_REQUEST': {'prefix': 'PR', 'padding': 4},
    'SERVICE_REQUEST': {'prefix': 'SR', 'padding': 4},
    'SERVICE_ORDER': {'prefix': 'SO', 'padding': 4},
    'PURCHASE_ORDER': {'prefix': 'PO', 'padding': 4},
    'BILL': {'prefix': 'BILL', 'padding': 4},
    'EMPLOYEE': {'prefix': 'EMP', 'padding': 4},
    'PROJECT': {'prefix': 'PROJ', 'padding': 4},
    'CONTRACT': {'prefix': 'CNT', 'padding': 4},
    'SUPPORT_TICKET': {'prefix': 'TKT', 'padding': 4},
    'JOURNAL': {'prefix': 'DOC', 'padding': 4},
    'ITEM': {'prefix': 'ITEM', 'padding': 4},
    'CUSTOMER_ADVANCE': {'prefix': 'CADV', 'padding': 4},
    'VENDOR_ADVANCE': {'prefix': 'VADV', 'padding': 4},
}

# ERP login auto-created from HR → Employees (also see sync on Settings → Users).
# Override in .env for production: HR_EMPLOYEE_DEFAULT_PASSWORD=YourStrongSecret
HR_EMPLOYEE_DEFAULT_PASSWORD = config(
    'HR_EMPLOYEE_DEFAULT_PASSWORD',
    default='AlNajahEmployee123!',
)

# Outbound email (quotations, POs, HR). Company Settings SMTP overrides when filled in.
# In DEBUG, default backend prints messages to the runserver console if EMAIL_HOST is unset.
_default_email_backend = (
    'django.core.mail.backends.console.EmailBackend'
    if DEBUG
    else 'django.core.mail.backends.smtp.EmailBackend'
)
EMAIL_BACKEND = config('EMAIL_BACKEND', default=_default_email_backend)
EMAIL_HOST = config('EMAIL_HOST', default='')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='')

# Oracle ERP integration — disabled until ORACLE_SYNC_ENABLED=True and ORACLE_BASE_URL is set.
# apps.oracle_mock remains installed for local testing; nothing calls it automatically.
ORACLE_SYNC_ENABLED = config('ORACLE_SYNC_ENABLED', default=False, cast=bool)
ORACLE_BASE_URL = config('ORACLE_BASE_URL', default='')
ORACLE_AUTH_TOKEN = config('ORACLE_AUTH_TOKEN', default='')

