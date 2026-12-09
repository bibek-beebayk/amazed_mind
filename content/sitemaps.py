from types import SimpleNamespace
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Article, Topic

_SITE = SimpleNamespace(domain=urlparse(settings.SITE_URL).netloc)
_PROTOCOL = "https" if settings.SITE_URL.startswith("https") else "http"


class BaseSitemap(Sitemap):
    """Always list URLs on SITE_URL's host, whichever address the sitemap was requested on."""
    protocol = _PROTOCOL

    def get_urls(self, page=1, site=None, protocol=None):
        return super().get_urls(page=page, site=_SITE, protocol=_PROTOCOL)


class ArticleSitemap(BaseSitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Article.published.all()

    def lastmod(self, obj):
        return obj.updated_at


class TopicSitemap(BaseSitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Topic.objects.all()


class StaticSitemap(BaseSitemap):
    priority = 0.5

    def items(self):
        return ["home", "topic_list", "watch", "about"]

    def location(self, item):
        return reverse(item)

    def lastmod(self, item):
        if item in ("home", "topic_list"):
            latest = Article.published.order_by("-updated_at").first()
            return latest.updated_at if latest else None
        return None
