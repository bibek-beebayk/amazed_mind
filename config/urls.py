import os
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve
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

# Serve uploaded media from the volume in production (when not using S3/R2)
if not settings.DEBUG and not os.environ.get("AWS_STORAGE_BUCKET_NAME"):
    urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]

handler404 = "content.views.not_found"
