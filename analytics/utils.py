"""Privacy-friendly helpers: no cookies, no raw IPs stored. The visitor id is a hash that changes every day."""
import hashlib
import re
from datetime import datetime, time, timedelta
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from .models import DailyStat, Event

BOT_RE = re.compile(
    r"bot|crawl|spider|slurp|facebookexternalhit|headless|lighthouse|pingdom|uptime|monitor|python-|curl|wget|"
    r"httpclient|preview|fetch|scan|java/|go-http|axios|node-fetch|okhttp|postman", re.I)
SKIP_PREFIXES = ("/admin", "/analytics", "/a/", "/static", "/media", "/favicon", "/sitemap", "/robots", "/feed")
ARTICLE_RE = re.compile(r"^/stories/([\w-]+)/?$")
PID_RE = re.compile(r"^[A-Za-z0-9]{8,16}$")

SOURCES = [
    ("google.", "Google"), ("bing.", "Bing"), ("duckduckgo.", "DuckDuckGo"), ("yahoo.", "Yahoo"),
    ("ecosia.", "Ecosia"), ("yandex.", "Yandex"), ("baidu.", "Baidu"), ("brave.", "Brave Search"),
    ("youtube.", "YouTube"), ("youtu.be", "YouTube"), ("facebook.", "Facebook"), ("fb.", "Facebook"),
    ("instagram.", "Instagram"), ("tiktok.", "TikTok"), ("t.co", "X / Twitter"), ("twitter.", "X / Twitter"),
    ("x.com", "X / Twitter"), ("reddit.", "Reddit"), ("whatsapp.", "WhatsApp"), ("wa.me", "WhatsApp"),
    ("pinterest.", "Pinterest"), ("linkedin.", "LinkedIn"), ("lnkd.in", "LinkedIn"), ("telegram.", "Telegram"),
    ("t.me", "Telegram"), ("quora.", "Quora"),
]
COUNTRY_HEADERS = ("HTTP_CF_IPCOUNTRY", "HTTP_X_VERCEL_IP_COUNTRY", "HTTP_CLOUDFRONT_VIEWER_COUNTRY",
                   "HTTP_X_COUNTRY_CODE", "HTTP_X_APPENGINE_COUNTRY")


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")) or "0"


def visitor_hash(request):
    day = timezone.localdate().isoformat()
    raw = f"{settings.ANALYTICS_SALT}|{day}|{client_ip(request)}|{request.META.get('HTTP_USER_AGENT', '')}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def should_skip(request):
    ua = request.META.get("HTTP_USER_AGENT", "")
    if not ua or BOT_RE.search(ua):
        return True
    if request.META.get("HTTP_DNT") == "1" or request.META.get("HTTP_SEC_GPC") == "1":
        return True
    user = getattr(request, "user", None)
    return bool(user and user.is_authenticated and user.is_staff)  # your own visits don't count


def device_of(ua):
    if re.search(r"iPad|Tablet|PlayBook|Silk", ua) or (re.search(r"Android", ua) and not re.search(r"Mobile", ua)):
        return "tablet"
    if re.search(r"Mobi|iPhone|iPod|Android", ua):
        return "mobile"
    return "desktop"


def browser_of(ua):
    for pat, name in [(r"FBAN|FBAV|FB_IAB", "Facebook app"), (r"Instagram", "Instagram app"),
                      (r"musical_ly|Bytedance|TikTok", "TikTok app"), (r"Edg/|EdgA/", "Edge"),
                      (r"OPR/|Opera", "Opera"), (r"SamsungBrowser", "Samsung"), (r"Firefox|FxiOS", "Firefox"),
                      (r"Chrome|CriOS", "Chrome"), (r"Safari", "Safari")]:
        if re.search(pat, ua):
            return name
    return "Other"


def source_of(request, ref_host, utm):
    if utm:
        return utm.lower()[:60]
    host = (ref_host or "").lower().removeprefix("www.")
    if not host or host == request.get_host().lower().removeprefix("www."):
        return "Direct"
    for needle, name in SOURCES:
        if needle in host:
            return name
    return host[:60]


def country_of(request):
    for h in COUNTRY_HEADERS:
        v = request.META.get(h, "").strip().upper()
        if len(v) == 2 and v.isalpha() and v not in ("XX", "T1"):
            return v
    return ""


def clean_path(raw):
    path = urlparse(str(raw or "")).path[:300] or "/"
    if not path.startswith("/") or path.startswith(SKIP_PREFIXES):
        return None
    return path


def article_id_for(path):
    from content.models import Article
    m = ARTICLE_RE.match(path)
    if not m:
        return None
    return Article.published.filter(slug=m.group(1)).values_list("pk", flat=True).first()


def rate_limited(visitor, limit=120):
    key = f"an:rl:{visitor}:{timezone.now():%Y%m%d%H%M}"
    cache.add(key, 0, 90)
    try:
        return cache.incr(key) > limit
    except ValueError:
        return False


def record_search(request, term, results):
    """Called from the search view: log what people look for (and what they can't find)."""
    term = " ".join(term.lower().split())[:150]
    if not term or should_skip(request):
        return
    ua = request.META.get("HTTP_USER_AGENT", "")
    Event.objects.create(kind=Event.SEARCH, path="/search/", visitor=visitor_hash(request), label=term,
                         num=results, device=device_of(ua), country=country_of(request))


def rollup(keep_days=None):
    """Condense raw events older than the retention window into DailyStat, then delete them."""
    keep_days = keep_days or settings.ANALYTICS_RETENTION_DAYS
    cutoff = timezone.make_aware(datetime.combine(timezone.localdate() - timedelta(days=keep_days), time.min))
    old = Event.objects.filter(created_at__lt=cutoff)
    if not old.exists():
        return 0
    from django.db.models.functions import TruncDate
    rows = (old.filter(kind=Event.VIEW).annotate(d=TruncDate("created_at"))
            .values("d", "path", "article").annotate(v=Count("id"), u=Count("visitor", distinct=True)))
    with transaction.atomic():
        for r in rows:
            stat, _ = DailyStat.objects.get_or_create(date=r["d"], path=r["path"],
                                                      defaults={"article_id": r["article"], "views": 0, "visitors": 0})
            stat.views += r["v"]
            stat.visitors += r["u"]
            stat.article_id = stat.article_id or r["article"]
            stat.save()
        deleted, _ = old.delete()
    return deleted


def maybe_rollup():
    """Run the rollup at most once a day per server process; failures never affect visitors."""
    if cache.add(f"an:rollup:{timezone.localdate()}", 1, 86400):
        try:
            rollup()
        except Exception:
            pass
