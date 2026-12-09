from django.core.management.base import BaseCommand
from analytics.utils import rollup


class Command(BaseCommand):
    help = "Roll raw analytics events older than the retention window into daily totals and delete them."

    def add_arguments(self, parser):
        parser.add_argument("--keep-days", type=int, default=None)

    def handle(self, *args, **opts):
        n = rollup(opts["keep_days"])
        self.stdout.write(f"Rolled up and removed {n} old event(s).")
