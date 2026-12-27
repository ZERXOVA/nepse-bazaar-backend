import os
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.urls import reverse_lazy
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default="False"):
    return os.getenv(name, default).lower() in ("1", "true", "yes")


def env_list(name, default=""):
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


TESTING = "test" in sys.argv
DEBUG = env_bool("DEBUG")
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    if not (DEBUG or TESTING):
        raise ImproperlyConfigured("Set the SECRET_KEY environment variable.")
    SECRET_KEY = "local-development-only-key-never-use-in-production-0123456789"

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])

INSTALLED_APPS = [
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    *[f"apps.{name}" for name in (
        "accounts", "market", "companies", "wallet", "trading", "portfolio",
        "watchlist", "announcements", "analytics", "reports", "predictions",
    )],
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

if not os.getenv("DATABASE_URL") and not (DEBUG or TESTING):
    raise ImproperlyConfigured("Set DATABASE_URL to your PostgreSQL database.")
DATABASES = {"default": dj_database_url.parse(
    os.getenv("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60
)}

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{n}"} for n in (
        "UserAttributeSimilarityValidator", "MinimumLengthValidator",
        "CommonPasswordValidator", "NumericPasswordValidator",
    )
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kathmandu"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": (
        "django.contrib.staticfiles.storage.StaticFilesStorage" if (DEBUG or TESTING)
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    )},
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

if not DEBUG and not TESTING:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_RATES": {"auth": "20/min"},
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}

# ---- Simulator settings ----
YONEPSE_BASE_URL = "https://raw.githubusercontent.com/Shubhamnpk/yonepse/main/"
OHLC_BASE_URL = "https://raw.githubusercontent.com/menaceXnadin/nepse-historical-market-data-csv/HEAD/"
SIMULATE_MARKET_OPEN = env_bool("SIMULATE_MARKET_OPEN")
INITIAL_BALANCE = Decimal("1000000.00")
MAX_DEPOSIT = Decimal("10000000.00")

# EDUCATIONAL SIMULATION RATES, not official NEPSE rates. Change them here only.
TRADING_CHARGES = {
    "commission_percent": Decimal("0.40"),
    "sebon_fee_percent": Decimal("0.015"),
    "dp_fee": Decimal("25.00"),           # flat, per executed order
    "capital_gains_tax_percent": Decimal("7.5"),  # only on profit when selling
}

# ---- Admin ----
UNFOLD = {
   "SITE_TITLE": "NEPSE Bazaar Admin",
   "SITE_HEADER": "NEPSE Bazaar",
    "SITE_SYMBOL": "trending_up",
    "STYLES": [lambda request: static("admin_theme.css")],
    "DASHBOARD_CALLBACK": "config.dashboard.dashboard_callback",
    "COLORS": {
    "primary": {
        "50": "#f0fdf4",
        "100": "#dcfce7",
        "200": "#bbf7d0",
        "300": "#86efac",
        "400": "#4ade80",
        "500": "#22c55e",
        "600": "#16a34a",
        "700": "#15803d",
        "800": "#166534",
        "900": "#14532d",
        "950": "#052e16",
    },
},
    "SIDEBAR": {"show_search": True, "navigation": [
        {"title": title, "separator": True, "items": [
            {"title": label, "icon": icon, "link": reverse_lazy(f"admin:{name}_changelist")}
            for label, icon, name in items
        ]}
        for title, items in (
            ("Accounts", [("Users", "group", "auth_user")]),
            ("Wallet", [("Wallets", "account_balance_wallet", "wallet_wallet"),
                        ("Transactions", "receipt_long", "wallet_wallettransaction")]),
            ("Trading", [("Orders", "list_alt", "trading_order"), ("Trades", "swap_horiz", "trading_trade"),
                         ("Order history", "history", "trading_orderhistory")]),
            ("Portfolio", [("Holdings", "pie_chart", "portfolio_holding"),
                           ("Watchlist", "star", "watchlist_watchlistitem")]),
            ("Content", [("Announcements", "campaign", "announcements_announcement")]),
        )
    ]},
}
STATICFILES_DIRS = [BASE_DIR / "static"]
