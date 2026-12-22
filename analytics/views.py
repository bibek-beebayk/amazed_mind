import json
from datetime import datetime, time, timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Avg, Count, Max, Q, Sum
from django.db.models.functions import TruncDate, TruncHour
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import utils
from .models import DailyStat, Event

NO_CONTENT = HttpResponse(status=204)


@csrf_exempt
@require_POST
def collect(request):
    """Receives tiny JSON beacons from static/js/analytics.js. Always answers 204 so nothing leaks."""
    if utils.should_skip(request) or len(request.body) > 2000:
        return HttpResponse(status=204)
    try:
        data = json.loads(request.body or b"{}")
        kind = str(data.get("k", ""))
    except (ValueError, AttributeError):
        return HttpResponse(status=204)
    visitor = utils.visitor_hash(request)
    if utils.rate_limited(visitor):
        return HttpResponse(status=204)
    utils.maybe_rollup()
    path = utils.clean_path(data.get("path"))
    pid = str(data.get("pid", ""))
    pid = pid if utils.PID_RE.match(pid) else ""
    ua = request.META.get("HTTP_USER_AGENT", "")

    if kind == "view" and path:
        Event.objects.create(
            kind=Event.VIEW, path=path, article_id=utils.article_id_for(path), visitor=visitor, pid=pid,
            source=utils.source_of(request, str(data.get("ref", ""))[:100], str(data.get("utm", ""))[:60]),
            device=utils.device_of(ua), browser=utils.browser_of(ua), country=utils.country_of(request))
    elif kind == "engage" and pid:
        try:
            sec = max(0, min(1800, int(data.get("sec", 0))))
            scroll = max(0, min(100, int(data.get("scroll", 0))))
        except (TypeError, ValueError):
            return HttpResponse(status=204)
        Event.objects.filter(kind=Event.VIEW, pid=pid, visitor=visitor,
                             created_at__gte=timezone.now() - timedelta(hours=6)).update(seconds=sec, scroll=scroll)
    elif kind == "click" and path:
        label = str(data.get("label", "")).strip()[:150]
        if label:
            Event.objects.create(kind=Event.CLICK, path=path, visitor=visitor, label=label,
                                 device=utils.device_of(ua), source="")
    elif kind in (Event.QUIZ_START, Event.QUIZ_DONE) and path:
        article_id = utils.article_id_for(path)
        try:
            total = max(0, min(50, int(data.get("total", 0))))
            score = max(0, min(total, int(data.get("score", 0))))
        except (TypeError, ValueError):
            return HttpResponse(status=204)
        if article_id and total:
            done = kind == Event.QUIZ_DONE
            Event.objects.create(kind=kind, path=path, article_id=article_id, visitor=visitor,
                                 num=score if done else 0, label=str(total), device=utils.device_of(ua))
    elif kind == Event.DAILY and path:
        from content.models import QuizQuestion
        try:
            question = int(data.get("question", 0))
            right = 1 if int(data.get("score", 0)) == 1 else 0
        except (TypeError, ValueError, OverflowError):
            return HttpResponse(status=204)
        article_id = (QuizQuestion.objects.filter(pk=question).values_list("article_id", flat=True).first()
                      if 0 < question < 2**31 else None)
        if article_id:
            Event.objects.create(kind=kind, path=path, article_id=article_id, visitor=visitor, num=right,
                                 device=utils.device_of(ua))
    return HttpResponse(status=204)


def _day_start(d):
    return timezone.make_aware(datetime.combine(d, time.min))


def _pct(now, before):
    if not before:
        return None
    return round((now - before) / before * 100)


def _unique(qs):
    return qs.annotate(d=TruncDate("created_at")).values("d", "visitor").distinct().count()


def _chart(views_qs, days, start):
    """Build an SVG-friendly series: bars for views, a line for daily visitors."""
    hourly = days == 1
    trunc = TruncHour if hourly else TruncDate
    rows = (views_qs.annotate(b=trunc("created_at")).values("b")
            .annotate(v=Count("id"), u=Count("visitor", distinct=True)).order_by("b"))
    got = {r["b"]: r for r in rows}
    buckets = []
    if hourly:
        t = start
        for _ in range(24):
            buckets.append(t)
            t += timedelta(hours=1)
        got = {timezone.localtime(k).replace(minute=0, second=0, microsecond=0): v for k, v in got.items()}
        buckets = [timezone.localtime(b) for b in buckets]
    else:
        today = timezone.localdate()
        buckets = [today - timedelta(days=days - 1 - i) for i in range(days)]
    points = [{"label": (b.strftime("%H:00") if hourly else b.strftime("%b %d").replace(" 0", " ")),
               "v": got.get(b, {}).get("v", 0), "u": got.get(b, {}).get("u", 0)} for b in buckets]
    top = max([p["v"] for p in points] + [1])
    w, h, pad_l, pad_b = 720, 220, 8, 8
    n = len(points)
    slot = (w - pad_l) / n
    line = []
    for i, p in enumerate(points):
        p["x"] = round(pad_l + i * slot + slot * 0.12, 1)
        p["w"] = round(max(2, slot * 0.76), 1)
        p["h"] = round(p["v"] / top * (h - pad_b - 14), 1) if p["v"] else 0
        p["y"] = round(h - pad_b - p["h"], 1)
        uy = round(h - pad_b - p["u"] / top * (h - pad_b - 14), 1)
        line.append(f"{round(p['x'] + p['w'] / 2, 1)},{uy}")
    marks = [dict(points[0], a="start"), dict(points[n // 2], a="middle"), dict(points[-1], a="end")] if n > 2 else points
    for m in marks:
        if m["a"] if "a" in m else False:
            m["x"] = round(m["x"] + (m["w"] / 2 if m["a"] == "middle" else m["w"] if m["a"] == "end" else 0), 1)
    return {"points": points, "line": " ".join(line), "top": top, "w": w, "h": h, "marks": marks}


@staff_member_required
def dashboard(request):
    utils.maybe_rollup()
    try:
        days = int(request.GET.get("range", 7))
    except ValueError:
        days = 7
    days = days if days in (1, 7, 30, 90) else 7
    now = timezone.now()
    start = _day_start(timezone.localdate() - timedelta(days=days - 1))
    prev_start = start - timedelta(days=days)

    views = Event.objects.filter(kind=Event.VIEW, created_at__gte=start)
    prev = Event.objects.filter(kind=Event.VIEW, created_at__gte=prev_start, created_at__lt=start)
    n_views, n_prev = views.count(), prev.count()
    n_vis, n_vis_prev = _unique(views), _unique(prev)
    eng = views.filter(seconds__gt=0)
    avg_time = eng.aggregate(a=Avg("seconds"))["a"] or 0
    art_eng = eng.filter(article__isnull=False)
    finish = round(art_eng.filter(scroll__gte=90).count() / art_eng.count() * 100) if art_eng.exists() else None

    top_articles = list(views.filter(article__isnull=False)
                        .values("article__title", "article__slug", "article__topic__name")
                        .annotate(v=Count("id"), u=Count("visitor", distinct=True),
                                  t=Avg("seconds", filter=Q(seconds__gt=0)),
                                  done=Count("id", filter=Q(scroll__gte=90, seconds__gt=0)),
                                  e=Count("id", filter=Q(seconds__gt=0)))
                        .order_by("-v")[:10])
    for a in top_articles:
        a["finish"] = round(a["done"] / a["e"] * 100) if a["e"] else None
        a["t"] = round(a["t"]) if a["t"] else None

    def top(qs, field, limit=8, exclude_blank=True):
        if exclude_blank:
            qs = qs.exclude(**{field: ""})
        rows = list(qs.values(field).annotate(n=Count("id")).order_by("-n")[:limit])
        total = sum(r["n"] for r in rows) or 1
        for r in rows:
            r["name"], r["pct"] = r[field], round(r["n"] / total * 100)
        return rows

    searches = Event.objects.filter(kind=Event.SEARCH, created_at__gte=start)
    s_rows = list(searches.values("label").annotate(n=Count("id"), found=Max("num")).order_by("-n")[:30])
    clicks = Event.objects.filter(kind=Event.CLICK, created_at__gte=start)
    countries = top(views, "country")

    quizzes = list(Event.objects.filter(kind__in=[Event.QUIZ_START, Event.QUIZ_DONE], created_at__gte=start,
                                        article__isnull=False)
                   .values("article__title", "article__slug")
                   .annotate(starts=Count("id", filter=Q(kind=Event.QUIZ_START)),
                             done=Count("id", filter=Q(kind=Event.QUIZ_DONE)),
                             score=Avg("num", filter=Q(kind=Event.QUIZ_DONE)))
                   .order_by("-starts")[:10])

    ctx = {
        "days": days, "ranges": [(1, "Today"), (7, "7 days"), (30, "30 days"), (90, "90 days")],
        "n_views": n_views, "views_delta": _pct(n_views, n_prev),
        "n_vis": n_vis, "vis_delta": _pct(n_vis, n_vis_prev),
        "avg_label": f"{int(avg_time // 60)}m {int(avg_time % 60)}s" if avg_time >= 60 else f"{round(avg_time)}s",
        "finish": finish,
        "live": Event.objects.filter(kind=Event.VIEW, created_at__gte=now - timedelta(minutes=5))
                .values("visitor").distinct().count(),
        "chart": _chart(views, days, start),
        "top_articles": top_articles,
        "top_topics": top(views.filter(article__isnull=False), "article__topic__name", 6),
        "top_pages": top(views.filter(article__isnull=True), "path", 6),
        "sources": top(views, "source", 8),
        "devices": top(views, "device", 3),
        "browsers": top(views, "browser", 6),
        "countries": countries,
        "quizzes": quizzes,
        "daily": Event.objects.filter(kind=Event.DAILY, created_at__gte=start)
                 .aggregate(n=Count("id"), right=Count("id", filter=Q(num=1))),
        "searches": s_rows[:10], "no_results": [s for s in s_rows if s["found"] == 0][:10],
        "clicks": top(clicks, "label", 10),
        "all_time": (DailyStat.objects.aggregate(s=Sum("views"))["s"] or 0)
                    + Event.objects.filter(kind=Event.VIEW).count(),
    }
    return render(request, "analytics/dashboard.html", ctx)
