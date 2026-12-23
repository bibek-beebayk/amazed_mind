import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]
SITE_URL = os.environ.get("SITE_URL", "http://localhost:8000").rstrip("/")  # your public https address, no trailing slash
GOOGLE_SITE_VERIFICATION = os.environ.get("GOOGLE_SITE_VERIFICATION", "")  # token for Google Search Console (HTML tag method)
GA_MEASUREMENT_ID = os.environ.get("GA_MEASUREMENT_ID", "" if DEBUG else "G-DJ98C1QZEL").strip()  # Google Analytics 4; set it empty to turn it off
# In-app analytics: salt for the anonymous daily visitor hash (set a long random value in production)
ANALYTICS_SALT = os.environ.get("ANALYTICS_SALT") or SECRET_KEY
ANALYTICS_RETENTION_DAYS = int(os.environ.get("ANALYTICS_RETENTION_DAYS", "90"))

# Railway sets RAILWAY_PUBLIC_DOMAIN (e.g. amazed-mind-production.up.railway.app)
RAILWAY_HOST = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
if RAILWAY_HOST:
    ALLOWED_HOSTS.append(RAILWAY_HOST)

CSRF_TRUSTED_ORIGINS = [SITE_URL] if SITE_URL.startswith("https") else []
if RAILWAY_HOST:
    CSRF_TRUSTED_ORIGINS.append(f"https://{RAILWAY_HOST}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "content",
    "analytics",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "content.context_processors.site",
    ]},
}]

# DATABASE_URL (Railway) > DB_* variables > SQLite for a zero-setup local start.
if os.environ.get("DATABASE_URL"):
    from urllib.parse import unquote, urlparse
    _u = urlparse(os.environ["DATABASE_URL"])
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": _u.path.lstrip("/"),
        "USER": unquote(_u.username or ""),
        "PASSWORD": unquote(_u.password or ""),
        "HOST": _u.hostname,
        "PORT": _u.port or 5432,
    }}
elif os.environ.get("DB_NAME"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ.get("DB_USER", "postgres"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kathmandu"
USE_I18N = False
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage" if not DEBUG
                    else "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_URL = "media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))  # point at a Railway volume in production

# Uploaded cover images: use S3-compatible storage (Cloudflare R2, S3, ...) when configured.
# Container disk is wiped on each deploy unless MEDIA_ROOT points at a persistent volume.
# S3-compatible storage (Railway Bucket, Cloudflare R2, AWS S3). Accepts either Railway's own
# variable names (BUCKET, ENDPOINT, REGION, ACCESS_KEY_ID, SECRET_ACCESS_KEY) or the AWS_* names.
_bucket = os.environ.get("AWS_STORAGE_BUCKET_NAME") or os.environ.get("BUCKET")
USE_S3 = bool(_bucket)
PROXY_MEDIA = False
if USE_S3:
    # Images are served through the site at /media/... (not with expiring presigned URLs), so Google and
    # social networks get stable, cacheable image URLs. Set S3_PROXY_MEDIA=0 to go back to presigned URLs.
    PROXY_MEDIA = os.environ.get("S3_PROXY_MEDIA", "1") == "1"
    STORAGES["default"] = {"BACKEND": "content.storage.ProxiedS3Storage" if PROXY_MEDIA
                           else "storages.backends.s3.S3Storage"}
    AWS_STORAGE_BUCKET_NAME = _bucket  # must be the real S3 name (Railway: BUCKET), not the display name
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("SECRET_ACCESS_KEY")
    AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL") or os.environ.get("ENDPOINT") or None
    AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME") or os.environ.get("REGION") or None
    AWS_S3_ADDRESSING_STYLE = os.environ.get("AWS_S3_ADDRESSING_STYLE", "virtual")  # use "path" for older Railway buckets
    AWS_S3_SIGNATURE_VERSION = "s3v4"
    AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN") or None
    # Railway buckets are private: files are served with presigned (expiring) URLs.
    # If you use a public bucket / CDN domain, set AWS_QUERYSTRING_AUTH=0.
    AWS_QUERYSTRING_AUTH = os.environ.get("AWS_QUERYSTRING_AUTH", "1") == "1"
    AWS_QUERYSTRING_EXPIRE = int(os.environ.get("AWS_QUERYSTRING_EXPIRE", "86400"))
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False

YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")
YOUTUBE_CHANNEL_ID = os.environ.get("YOUTUBE_CHANNEL_ID", "")
# Videos up to this length (seconds) are imported as Shorts. YouTube Shorts can be up to 3 minutes.
YOUTUBE_SHORT_MAX_SECONDS = int(os.environ.get("YOUTUBE_SHORT_MAX_SECONDS", "180"))
SOCIAL = {
    "youtube": "https://www.youtube.com/channel/UCWzP5bubf8OlJcflyVGG-qA",
    "instagram": "https://www.instagram.com/amazedmind2020/",
    "tiktok": "https://www.tiktok.com/@amazedmind2020",
    "facebook": "https://www.facebook.com/profile.php?id=61595890897679",
}

if not DEBUG:
    SECURE_SSL_REDIRECT = os.environ.get("SECURE_SSL_REDIRECT", "1") == "1"
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
