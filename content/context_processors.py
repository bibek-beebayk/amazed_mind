from django.conf import settings
from .models import Topic


def site(request):
    canonical = settings.SITE_URL + request.path
    page = request.GET.get("page", "")
    if page.isdigit() and int(page) > 1:  # paginated pages are their own canonical page
        canonical += f"?page={int(page)}"
    return {
        "nav_topics": Topic.objects.all(),
        "SOCIAL": settings.SOCIAL,
        "SITE_URL": settings.SITE_URL,
        "CANONICAL_URL": canonical,
        "GOOGLE_SITE_VERIFICATION": settings.GOOGLE_SITE_VERIFICATION,
        "GA_MEASUREMENT_ID": settings.GA_MEASUREMENT_ID,
    }
