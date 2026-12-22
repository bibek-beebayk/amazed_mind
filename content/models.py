import html as html_lib
import math
import re
from functools import lru_cache

import markdown
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import slugify


@lru_cache(maxsize=512)
def _image_size(storage, name):
    """Cached (width, height). Uploaded file names are unique, so a size never changes."""
    with storage.open(name, "rb") as f:
        width, height = get_image_dimensions(f)
    if not width or not height:
        raise ValueError(f"not an image: {name}")  # raising keeps failures out of the cache
    return width, height


def _size_attrs(image):
    """width/height attributes so the browser reserves space before a lazy image loads."""
    try:
        width, height = _image_size(image.storage, image.name)
    except Exception:  # missing file or storage error: show the image without a reserved size
        return ""
    return f' width="{width}" height="{height}"'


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
        html = md.convert(self._embed_images(self.body))
        toc = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
        return html, toc

    IMAGE_TAG = re.compile(r"^[ \t]*\[\[image:(\d+)\]\][ \t\r]*$", re.MULTILINE)

    def _embed_images(self, text):
        """Replace a line like [[image:12]] with a <figure> for that article image."""
        if "[[image:" not in text:
            return text
        images = {img.pk: img for img in self.images.all()}

        def figure(match):
            img = images.get(int(match.group(1)))
            if not img:
                return ""
            alt = html_lib.escape(img.alt or img.caption or "", quote=True)
            cap = f"<figcaption>{html_lib.escape(img.caption)}</figcaption>" if img.caption else ""
            return (f'\n\n<figure class="article-figure"><img src="{html_lib.escape(img.image.url, quote=True)}" '
                    f'alt="{alt}"{_size_attrs(img.image)} loading="lazy">{cap}</figure>\n\n')

        return self.IMAGE_TAG.sub(figure, text)

    @property
    def takeaway_list(self):
        return [l.strip() for l in self.takeaways.splitlines() if l.strip()]

    @property
    def source_list(self):
        return [l.strip() for l in self.sources.splitlines() if l.strip()]


class ArticleImage(models.Model):
    """Extra pictures for an article body. Insert one with [[image:ID]] on its own line."""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="articles/")
    caption = models.CharField(max_length=200, blank=True)
    alt = models.CharField(max_length=200, blank=True, help_text="Describe the picture for screen readers.")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.caption or f"Image {self.pk}"


class QuizQuestion(models.Model):
    """One multiple-choice question in the quiz at the end of an article."""
    LETTERS = [("a", "A"), ("b", "B"), ("c", "C"), ("d", "D")]

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="quiz_questions")
    question = models.CharField(max_length=250)
    option_a = models.CharField("choice A", max_length=150)
    option_b = models.CharField("choice B", max_length=150)
    option_c = models.CharField("choice C", max_length=150, blank=True)
    option_d = models.CharField("choice D", max_length=150, blank=True)
    correct = models.CharField("correct choice", max_length=1, choices=LETTERS)
    explanation = models.CharField(max_length=300, blank=True, help_text="One line shown after answering.")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.question

    def clean(self):
        if self.correct and not getattr(self, f"option_{self.correct}"):
            raise ValidationError({"correct": "The correct choice is empty."})

    @property
    def options(self):
        """[(letter, text)] for the choices that are filled in."""
        return [(k, getattr(self, f"option_{k}")) for k, _ in self.LETTERS if getattr(self, f"option_{k}")]


class DailyQuestion(models.Model):
    """Which quiz question was the question of the day on each date, so none repeats early."""
    date = models.DateField(unique=True)
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name="daily_picks")

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date}: {self.question}"


class Fact(models.Model):
    text = models.CharField(max_length=300)
    source_url = models.URLField(blank=True)
    show_on = models.DateField(null=True, blank=True, unique=True, help_text="Leave empty to use as a fallback.")

    class Meta:
        ordering = ["-show_on"]

    def __str__(self):
        return self.text[:60]
