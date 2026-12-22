from datetime import timedelta

from django.contrib import admin, messages
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.http import HttpResponseRedirect
from django.urls import path, reverse
from .youtube import YouTubeSyncError, sync_channel
from .models import Article, ArticleImage, DailyQuestion, Fact, QuizQuestion, Topic, Video


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "color", "order")
    prepopulated_fields = {"slug": ("name",)}


class ArticleImageInline(admin.TabularInline):
    model = ArticleImage
    extra = 1
    fields = ("image", "caption", "alt", "order", "embed_code")
    readonly_fields = ("embed_code",)

    @admin.display(description="Paste this in the body")
    def embed_code(self, obj):
        return f"[[image:{obj.pk}]]" if obj.pk else "Save first to get the code"


class QuizQuestionInline(admin.StackedInline):
    model = QuizQuestion
    extra = 0
    verbose_name_plural = "Quiz (shown at the end of the article; 3 to 5 questions works well)"
    fields = ("question", ("option_a", "option_b"), ("option_c", "option_d"), ("correct", "order"), "explanation")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "is_published", "is_featured", "published_at", "views_30d", "avg_time", "read_minutes")
    list_filter = ("is_published", "is_featured", "topic")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    autocomplete_fields = ("related_video",)
    inlines = [ArticleImageInline, QuizQuestionInline]

    def get_queryset(self, request):
        since = timezone.now() - timedelta(days=30)
        recent = Q(events__kind="view", events__created_at__gte=since)
        return super().get_queryset(request).annotate(
            _v30=Count("events", filter=recent),
            _t=Avg("events__seconds", filter=recent & Q(events__seconds__gt=0)))

    @admin.display(description="Views (30d)", ordering="_v30")
    def views_30d(self, obj):
        return obj._v30

    @admin.display(description="Avg time", ordering="_t")
    def avg_time(self, obj):
        return f"{round(obj._t)}s" if obj._t else "-"

    fieldsets = (
        (None, {"fields": ("title", "slug", "topic", "excerpt", "body")}),
        ("Extras", {"fields": ("takeaways", "sources", "widget", "related_video", "cover", "cover_alt")}),
        ("Publishing", {"fields": ("is_published", "is_featured", "published_at")}),
    )


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ("title", "youtube_id", "is_short", "published_at")
    search_fields = ("title", "youtube_id")
    list_filter = ("is_short",)
    change_list_template = "admin/content/video/change_list.html"

    def get_urls(self):
        custom = [path("sync-youtube/", self.admin_site.admin_view(self.sync_youtube_view), name="content_video_sync")]
        return custom + super().get_urls()

    def sync_youtube_view(self, request):
        changelist = reverse("admin:content_video_changelist")
        if request.method != "POST":
            return HttpResponseRedirect(changelist)
        if not self.has_add_permission(request):
            self.message_user(request, "You do not have permission to add videos.", messages.ERROR)
            return HttpResponseRedirect(changelist)
        try:
            created, existing = sync_channel(50)
        except YouTubeSyncError as e:
            self.message_user(request, str(e), messages.ERROR)
        else:
            self.message_user(request, f"YouTube sync done: {created} new video(s), {existing} already on the site.",
                              messages.SUCCESS if created else messages.INFO)
        return HttpResponseRedirect(changelist)


@admin.register(DailyQuestion)
class DailyQuestionAdmin(admin.ModelAdmin):
    """A record of what ran each day. The site fills it in by itself."""
    list_display = ("date", "question")
    list_select_related = ("question",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Fact)
class FactAdmin(admin.ModelAdmin):
    list_display = ("text", "show_on")
