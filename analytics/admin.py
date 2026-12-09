from django.contrib import admin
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
