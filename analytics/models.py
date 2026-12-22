from django.db import models


class Event(models.Model):
    VIEW, SEARCH, CLICK = "view", "search", "click"
    QUIZ_START, QUIZ_DONE, DAILY = "quizstart", "quizdone", "daily"
    KINDS = [(VIEW, "Page view"), (SEARCH, "Search"), (CLICK, "Outbound click"),
             (QUIZ_START, "Quiz started"), (QUIZ_DONE, "Quiz finished"),
             (DAILY, "Question of the day answered")]

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    kind = models.CharField(max_length=10, choices=KINDS)
    path = models.CharField(max_length=300, blank=True)
    article = models.ForeignKey("content.Article", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="events")
    visitor = models.CharField(max_length=16, db_index=True, help_text="Daily-rotating anonymous hash")
    pid = models.CharField(max_length=16, blank=True, db_index=True, help_text="Page-view id used to attach time/scroll")
    source = models.CharField(max_length=60, blank=True)
    device = models.CharField(max_length=10, blank=True)
    browser = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=2, blank=True)
    seconds = models.PositiveSmallIntegerField(default=0, help_text="Active time on page")
    scroll = models.PositiveSmallIntegerField(default=0, help_text="Furthest point reached, 0-100")
    label = models.CharField(max_length=150, blank=True, help_text="Search term or click target")
    num = models.PositiveIntegerField(default=0, help_text="Search: number of results. Quiz finished: score. Daily question: 1 if correct")

    class Meta:
        indexes = [models.Index(fields=["kind", "created_at"])]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.kind} {self.path or self.label}"


class DailyStat(models.Model):
    """Long-term summary: raw events older than the retention window are rolled up into these rows."""
    date = models.DateField(db_index=True)
    path = models.CharField(max_length=300)
    article = models.ForeignKey("content.Article", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="daily_stats")
    views = models.PositiveIntegerField(default=0)
    visitors = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("date", "path")]
        ordering = ["-date"]
