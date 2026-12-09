from django import template
from django.utils.html import format_html

register = template.Library()

PALETTE = ["#FFC93C", "#FF6B5E", "#1FBFA8", "#8B5CF6", "#8FBBFF", "#9BE27C", "#fff", "#1D1B3A"]


@register.simple_tag
def art_style(article):
    """Flat decorative background for articles without a cover image."""
    seed = article.pk or 1
    c1 = PALETTE[seed % 8]
    c2 = PALETTE[(seed * 3 + 1) % 8]
    x1, y1 = 15 + (seed * 17) % 60, 25 + (seed * 11) % 45
    x2 = 20 + (seed * 29) % 60
    bg = article.topic.color
    style = (f"background:radial-gradient(circle at {x1}% {y1}%,{c1} 0 20%,transparent 20.5%),"
             f"radial-gradient(circle at {x2}% 78%,{c2} 0 12%,transparent 12.5%),{bg}")
    return format_html("{}", style)


@register.filter
def text_on(color):
    """Pick dark or light text for a hex background."""
    c = (color or "#FFFFFF").lstrip("#")
    try:
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return "#1D1B3A"
    return "#1D1B3A" if (r * 299 + g * 587 + b * 114) / 1000 > 110 else "#FFF4D6"
