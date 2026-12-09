import math

import markdown
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import slugify


class Topic(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default="#FFC93C", help_text="Hex colour, e.g. #FFC93C")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("topic_detail", args=[self.slug])


class Video(models.Model):
    title = models.CharField(max_length=200)
    youtube_id = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)
    is_short = models.BooleanField(default=False)
    published_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title

    @property
    def thumbnail(self):
        return f"https://i.ytimg.com/vi/{self.youtube_id}/hqdefault.jpg"

    @property
    def embed_url(self):
        return f"https://www.youtube-nocookie.com/embed/{self.youtube_id}"

    @property
    def watch_url(self):
        return f"https://www.youtube.com/watch?v={self.youtube_id}"


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_published=True, published_at__lte=timezone.now())


class Article(models.Model):
    WIDGETS = [("", "None"), ("birthday", "Birthday paradox slider")]

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    excerpt = models.TextField(max_length=400, help_text="One or two sentences shown on cards.")
    body = models.TextField(help_text="Markdown. Use ## for sections. For a callout: !!! tip \"Did you know?\" then indent the text by 4 spaces.")
    topic = models.ForeignKey(Topic, on_delete=models.PROTECT, related_name="articles")
    cover = models.ImageField(upload_to="covers/", blank=True)
    cover_alt = models.CharField(max_length=200, blank=True)
    takeaways = models.TextField(blank=True, help_text="One key takeaway per line.")
    sources = models.TextField(blank=True, help_text="One source per line. Plain text or URLs.")
    widget = models.CharField(max_length=20, choices=WIDGETS, blank=True, help_text="Optional interactive widget shown after the body.")
    related_video = models.ForeignKey(Video, null=True, blank=True, on_delete=models.SET_NULL, related_name="articles")
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    read_minutes = models.PositiveSmallIntegerField(default=1, editable=False)
    views = models.PositiveIntegerField(default=0, editable=False)

    objects = models.Manager()
    published = PublishedManager()

    class Meta:
        ordering = ["-published_at"]
        indexes = [models.Index(fields=["is_published", "-published_at"])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:50]
        words = len(strip_tags(self.body).split())
        self.read_minutes = max(1, math.ceil(words / 200))
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("article_detail", args=[self.slug])

    def render(self):
        """Return (html, toc) where toc is a list of (id, name) for H2 headings."""
        md = markdown.Markdown(extensions=["extra", "admonition", "toc", "sane_lists"],
                               extension_configs={"toc": {"toc_depth": "2"}})
        html = md.convert(self.body)
        toc = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
        return html, toc

    @property
    def takeaway_list(self):
        return [l.strip() for l in self.takeaways.splitlines() if l.strip()]

    @property
    def source_list(self):
        return [l.strip() for l in self.sources.splitlines() if l.strip()]


class Fact(models.Model):
    text = models.CharField(max_length=300)
    source_url = models.URLField(blank=True)
    show_on = models.DateField(null=True, blank=True, unique=True, help_text="Leave empty to use as a fallback.")

    class Meta:
        ordering = ["-show_on"]

    def __str__(self):
        return self.text[:60]
