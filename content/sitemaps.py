from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Article, Topic


class ArticleSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Article.published.all()

    def lastmod(self, obj):
        return obj.updated_at


class TopicSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Topic.objects.all()


class StaticSitemap(Sitemap):
    priority = 0.5

    def items(self):
        return ["home", "topic_list", "watch", "about"]

    def location(self, item):
        return reverse(item)
