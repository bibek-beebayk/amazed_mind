from urllib.parse import quote

from django.conf import settings
from storages.backends.s3 import S3Storage


class ProxiedS3Storage(S3Storage):
    """S3 storage whose public URL is the site's own /media/<name> address (see views.media_proxy)."""

    def url(self, name, parameters=None, expire=None, http_method=None):
        return "/" + settings.MEDIA_URL.strip("/") + "/" + quote(str(name).lstrip("/"), safe="/")
