from django.contrib import admin
from .models import Article, ArticleImage, Fact, Topic, Video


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


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "is_published", "is_featured", "published_at", "read_minutes", "views")
    list_filter = ("is_published", "is_featured", "topic")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    autocomplete_fields = ("related_video",)
    inlines = [ArticleImageInline]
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


@admin.register(Fact)
class FactAdmin(admin.ModelAdmin):
    list_display = ("text", "show_on")
