from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.generic import TemplateView

from content.feeds import LatestArticlesFeed
from content.sitemaps import ArticleSitemap, StaticSitemap, TopicSitemap

sitemaps = {"articles": ArticleSitemap, "topics": TopicSitemap, "static": StaticSitemap}

urlpatterns = [
    path("admin/", admin.site.urls),
    path("newsletter/", include("newsletter.urls")),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("feed.xml", LatestArticlesFeed(), name="feed"),
    path("robots.txt", TemplateView.as_view(template_name="robots.txt", content_type="text/plain")),
    path("", include("content.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "content.views.not_found"
