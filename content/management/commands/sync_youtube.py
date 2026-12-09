from django.core.management.base import BaseCommand, CommandError

from content.youtube import YouTubeSyncError, sync_channel


class Command(BaseCommand):
    help = "Import the channel's latest videos using the YouTube Data API (skips duplicates)."

    def add_arguments(self, parser):
        parser.add_argument("--max", type=int, default=50, help="How many of the latest uploads to look at.")

    def handle(self, *args, **opts):
        try:
            created, existing = sync_channel(opts["max"])
        except YouTubeSyncError as e:
            raise CommandError(str(e))
        self.stdout.write(self.style.SUCCESS(f"Imported {created} new video(s); {existing} already existed."))
