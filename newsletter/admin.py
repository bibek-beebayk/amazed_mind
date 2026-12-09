import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import Subscriber


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "confirmed", "created_at")
    list_filter = ("confirmed",)
    search_fields = ("email",)
    actions = ["export_csv"]

    @admin.action(description="Export selected as CSV")
    def export_csv(self, request, queryset):
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = "attachment; filename=subscribers.csv"
        w = csv.writer(resp)
        w.writerow(["email", "confirmed", "created_at"])
        for s in queryset:
            w.writerow([s.email, s.confirmed, s.created_at.isoformat()])
        return resp
