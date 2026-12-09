from django.conf import settings
from .models import Topic


def site(request):
    return {"nav_topics": Topic.objects.all(), "SOCIAL": settings.SOCIAL, "SITE_URL": settings.SITE_URL}
