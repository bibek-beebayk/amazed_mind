from django.contrib import admin
from .insights import admin_widgets
from .models import DailyStat, Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "kind", "path", "label", "source", "device", "seconds", "scroll")
    list_filter = ("kind", "device", "source")
    date_hierarchy = "created_at"
    search_fields = ("path", "label")


@admin.register(DailyStat)
class DailyStatAdmin(admin.ModelAdmin):
    list_display = ("date", "path", "views", "visitors")
    date_hierarchy = "date"


# Put the visual analytics on the admin home page (templates/admin/index.html shows them).
_original_index = admin.site.index


def _index_with_analytics(request, extra_context=None):
    ctx = dict(extra_context or {})
    try:
        ctx["an"] = admin_widgets(request)
    except Exception:  # never break the admin home if analytics has a problem
        ctx["an"] = None
    return _original_index(request, ctx)


admin.site.index = _index_with_analytics
