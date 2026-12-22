import hashlib
import mimetypes
import re
from datetime import date

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db import connection
from django.db.models import F, Max, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from analytics.utils import record_search

from .models import Article, DailyQuestion, Fact, QuizQuestion, Topic, Video

QUICK_MAX_MINUTES = 4


def daily_question(today):
    """The same quiz question for everyone all day; every question gets a turn before any repeats."""
    public = QuizQuestion.objects.filter(article__in=Article.published.all()).select_related("article")
    pick = DailyQuestion.objects.filter(date=today).first()
    if pick:
        question = public.filter(pk=pick.question_id).first()
        if question:
            return question
    ids = list(public.values_list("pk", flat=True))
    if not ids:
        return None
    # When each question last ran; never-used ones sort first, in a shuffled order.
    last_used = dict(DailyQuestion.objects.exclude(date=today).values_list("question").annotate(Max("date")))
    chosen = min(ids, key=lambda pk: (last_used.get(pk, date.min), hashlib.sha256(str(pk).encode()).hexdigest()))
    if pick:  # today's story was taken down
        pick.question_id = chosen
        pick.save(update_fields=["question"])
    else:  # get_or_create: if two visitors arrive at once, both get the row that was saved first
        chosen = DailyQuestion.objects.get_or_create(date=today, defaults={"question_id": chosen})[0].question_id
    return public.get(pk=chosen)


def home(request):
    qs = Article.published.select_related("topic")
    featured = qs.filter(is_featured=True).first() or qs.first()
    latest = qs.exclude(pk=featured.pk) if featured else qs
    today = timezone.localdate()
    fact = Fact.objects.filter(show_on=today).first() or Fact.objects.filter(show_on__isnull=True).first() \
        or Fact.objects.first()
    return render(request, "home.html", {
        "featured": featured,
        "daily": daily_question(today),
        "daily_day": today.toordinal(),
        "fact": fact,
        # skip stories already shown above, so the list adds something new
        "quick": qs.filter(read_minutes__lte=QUICK_MAX_MINUTES).exclude(
            pk__in=[a.pk for a in latest[:6]] + ([featured.pk] if featured else []))[:4],
        "latest": latest[:6],
        "popular": qs.order_by("-views")[:5],
        "videos": Video.objects.filter(is_short=False)[:3],
    })


def article_detail(request, slug):
    article = get_object_or_404(Article.published.select_related("topic", "related_video"), slug=slug)
    Article.objects.filter(pk=article.pk).update(views=F("views") + 1)
    html, toc = article.render()
    related = list(Article.published.filter(topic=article.topic).exclude(pk=article.pk).select_related("topic")[:3])
    if len(related) < 3:  # top up with the newest articles from other topics
        skip = [article.pk] + [r.pk for r in related]
        related += list(Article.published.exclude(pk__in=skip).select_related("topic")[:3 - len(related)])
    cover_abs = ""
    if article.cover:
        cu = article.cover.url
        cover_abs = cu if cu.startswith("http") else settings.SITE_URL + cu
    # A drop cap on a narrow letter such as "I" looks like a stray bar, so skip it there.
    first = re.match(r"\s*<p>(?:<[^>]+>)*\s*(\w)", html)
    return render(request, "article_detail.html", {
        "dropcap": bool(first) and first.group(1) not in "IJ",
        "quiz": list(article.quiz_questions.all()),
        "article": article, "body_html": html, "toc": toc, "related": related, "cover_abs": cover_abs,
    })


def topic_list(request):
    return render(request, "topic_list.html", {"topics": Topic.objects.all()})


def topic_detail(request, slug):
    topic = get_object_or_404(Topic, slug=slug)
    sort = request.GET.get("sort", "all")
    qs = Article.published.filter(topic=topic).select_related("topic")
    if sort == "popular":
        qs = qs.order_by("-views", "-published_at")
    elif sort == "quick":
        qs = qs.filter(read_minutes__lte=QUICK_MAX_MINUTES)
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    chips = [("all", "All"), ("popular", "Most read"), ("quick", "Quick reads")]
    return render(request, "topic_detail.html", {"topic": topic, "page": page, "sort": sort, "chips": chips})


def watch(request):
    page = Paginator(Video.objects.all(), 12).get_page(request.GET.get("page"))
    return render(request, "watch.html", {"page": page})


def about(request):
    return render(request, "about.html")


def search(request):
    q = request.GET.get("q", "").strip()
    results = Article.published.none()
    if q:
        base = Article.published.select_related("topic")
        if connection.vendor == "postgresql":
            from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
            vector = SearchVector("title", weight="A") + SearchVector("excerpt", weight="B") + SearchVector("body", weight="C")
            query = SearchQuery(q)
            results = base.annotate(rank=SearchRank(vector, query)).filter(rank__gt=0.0).order_by("-rank")
        else:  # SQLite fallback for local development
            results = base.filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(body__icontains=q))
    page = Paginator(results, 12).get_page(request.GET.get("page"))
    if q and page.number == 1:
        record_search(request, q, page.paginator.count)
    suggestions = []
    if q and not page.paginator.count:
        suggestions = Article.published.select_related("topic").order_by("-views", "-published_at")[:3]
    return render(request, "search.html", {"q": q, "page": page, "suggestions": suggestions})


def not_found(request, exception):
    return render(request, "404.html", status=404)


def media_proxy(request, path):
    """Stream an uploaded image from S3-compatible storage with long-lived cache headers."""
    if path.startswith("/") or ".." in path.split("/"):
        raise Http404
    try:
        f = default_storage.open(path, "rb")
    except FileNotFoundError:
        raise Http404
    resp = FileResponse(f, content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")
    resp["Cache-Control"] = "public, max-age=31536000, immutable"  # file names are unique, so this is safe
    return resp
