"""Visual summaries for the Django admin home page."""
from datetime import timedelta

from django.db.models import Avg, Count, Max, Q
from django.db.models.functions import ExtractHour, ExtractWeekDay
from django.utils import timezone

from content.models import Article
from .models import Event
from .views import _chart, _day_start, _pct, _unique

PALETTE = ["#8B5CF6", "#FF6B5E", "#FFC93C", "#1FBFA8", "#8FBBFF", "#9BE27C", "#C2A8FF", "#FF8C7F"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def donut(rows, key):
    """rows: [{key:.., n:..}] -> segments for an SVG donut drawn with stroke-dasharray (circumference = 100)."""
    total = sum(r["n"] for r in rows) or 1
    out, offset = [], 0.0
    for i, r in enumerate(rows):
        pct = r["n"] / total * 100
        out.append({"name": r[key] or "Unknown", "n": r["n"], "pct": round(pct), "len": round(pct, 2),
                    "rest": round(100 - pct, 2), "offset": round(25 - offset, 2), "color": PALETTE[i % len(PALETTE)]})
        offset += pct
    return {"segments": out, "total": sum(r["n"] for r in rows)}


def top_rows(qs, field, limit=6):
    rows = list(qs.exclude(**{field: ""}).values(field).annotate(n=Count("id")).order_by("-n")[:limit])
    return donut(rows, field)


def heatmap(views):
    """Weekday x hour grid (local time) showing when readers visit."""
    counts = {}
    for r in (views.annotate(wd=ExtractWeekDay("created_at"), hr=ExtractHour("created_at"))
              .values("wd", "hr").annotate(n=Count("id"))):
        counts[((r["wd"] + 5) % 7, r["hr"])] = r["n"]  # Django: 1=Sunday -> our 0=Monday
    top = max(counts.values(), default=0)
    rows = []
    for d in range(7):
        cells = []
        for h in range(24):
            n = counts.get((d, h), 0)
            cells.append({"n": n, "op": round(0.12 + 0.88 * n / top, 2) if n else 0.0, "h": h})
        rows.append({"day": DAYS[d], "cells": cells})
    best = max(counts, key=counts.get) if counts else None
    best_label = f"{DAYS[best[0]]} around {best[1]:02d}:00" if best else ""
    return {"rows": rows, "best": best_label, "has": bool(counts)}


def funnel(views):
    arts = views.filter(article__isnull=False)
    steps = [("Opened a story", arts.count()),
             ("Stayed 10s+", arts.filter(seconds__gte=10).count()),
             ("Read half", arts.filter(seconds__gte=10, scroll__gte=50).count()),
             ("Finished", arts.filter(seconds__gte=10, scroll__gte=90).count())]
    top = steps[0][1] or 1
    return [{"label": l, "n": n, "w": max(2, round(n / top * 100)) if n else 0,
             "pct": round(n / top * 100)} for l, n in steps], steps[0][1] > 0


def top_stories(views, limit=8):
    rows = list(views.filter(article__isnull=False).values("article__title", "article__id")
                .annotate(v=Count("id"), e=Count("id", filter=Q(seconds__gt=0)),
                          done=Count("id", filter=Q(seconds__gt=0, scroll__gte=90)),
                          t=Avg("seconds", filter=Q(seconds__gt=0))).order_by("-v")[:limit])
    top = rows[0]["v"] if rows else 1
    for r in rows:
        r["w"] = max(3, round(r["v"] / top * 100))
        r["finish"] = round(r["done"] / r["e"] * 100) if r["e"] >= 2 else None
        r["tone"] = "none" if r["finish"] is None else "good" if r["finish"] >= 40 else "ok" if r["finish"] >= 15 else "low"
        r["t"] = round(r["t"]) if r["t"] else None
    return rows


def attention(views, since, days):
    now = timezone.now()
    quiet = list(Article.published.filter(published_at__lte=now - timedelta(days=7))
                 .annotate(v=Count("events", filter=Q(events__kind="view", events__created_at__gte=since)))
                 .filter(v__lte=2).order_by("v", "-published_at").values("id", "title", "v")[:5])
    leaving = [r for r in top_stories(views, 20) if r["e"] >= 3 and r["finish"] is not None and r["finish"] < 10][:5]
    gaps = list(Event.objects.filter(kind=Event.SEARCH, created_at__gte=since).values("label")
                .annotate(n=Count("id"), found=Max("num")).filter(found=0).order_by("-n")[:5])
    return {"quiet": quiet, "leaving": leaving, "gaps": gaps,
            "any": bool(quiet or leaving or gaps)}


def admin_widgets(request):
    try:
        days = int(request.GET.get("range", 30))
    except ValueError:
        days = 30
    days = days if days in (7, 30, 90) else 30
    start = _day_start(timezone.localdate() - timedelta(days=days - 1))
    prev_start = start - timedelta(days=days)
    views = Event.objects.filter(kind=Event.VIEW, created_at__gte=start)
    prev = Event.objects.filter(kind=Event.VIEW, created_at__gte=prev_start, created_at__lt=start)
    n_views, n_vis = views.count(), _unique(views)
    eng = views.filter(seconds__gt=0)
    art_eng = eng.filter(article__isnull=False)
    chart = _chart(views, days, start)
    fun, fun_has = funnel(views)
    return {
        "days": days, "ranges": [(7, "7 days"), (30, "30 days"), (90, "90 days")],
        "n_views": n_views, "views_delta": _pct(n_views, prev.count()),
        "n_vis": n_vis, "vis_delta": _pct(n_vis, _unique(prev)),
        "avg_time": round(eng.aggregate(a=Avg("seconds"))["a"] or 0),
        "finish": round(art_eng.filter(scroll__gte=90).count() / art_eng.count() * 100) if art_eng.exists() else None,
        "live": Event.objects.filter(kind=Event.VIEW, created_at__gte=timezone.now() - timedelta(minutes=5))
                .values("visitor").distinct().count(),
        "chart": chart,
        "spark_v": " ".join(f"{i * 100 / max(len(chart['points']) - 1, 1):.1f},{30 - p['v'] / chart['top'] * 28:.1f}"
                            for i, p in enumerate(chart["points"])),
        "sources": top_rows(views, "source"), "devices": top_rows(views, "device", 3),
        "topics": top_rows(views.filter(article__isnull=False), "article__topic__name"),
        "heat": heatmap(views), "funnel": fun, "funnel_has": fun_has,
        "stories": top_stories(views), "attn": attention(views, start, days),
    }
