import os
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve
from django.views.generic import RedirectView, TemplateView

from content.feeds import LatestArticlesFeed
from content.views import media_proxy
from content.sitemaps import ArticleSitemap, StaticSitemap, TopicSitemap

sitemaps = {"articles": ArticleSitemap, "topics": TopicSitemap, "static": StaticSitemap}

urlpatterns = [
    path("favicon.ico", RedirectView.as_view(url="/static/img/favicon.ico", permanent=True)),
    path("admin/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("feed.xml", LatestArticlesFeed(), name="feed"),
    path("robots.txt", TemplateView.as_view(template_name="robots.txt", content_type="text/plain")),
    path("", include("analytics.urls")),
    path("", include("content.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Images stored in S3-compatible storage are streamed through the site so their URLs never expire
if settings.USE_S3 and settings.PROXY_MEDIA:
    urlpatterns.insert(0, re_path(r"^media/(?P<path>.*)$", media_proxy))

# Serve uploaded media from the volume in production (when not using S3/R2)
if not settings.DEBUG and not settings.USE_S3:
    urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]

handler404 = "content.views.not_found"
