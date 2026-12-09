import json
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.dateparse import parse_datetime

from content.models import Video


class Command(BaseCommand):
    help = "Import the channel's latest videos using the YouTube Data API (skips duplicates)."

    def add_arguments(self, parser):
        parser.add_argument("--max", type=int, default=25)

    def handle(self, *args, **opts):
        key, channel = settings.YOUTUBE_API_KEY, settings.YOUTUBE_CHANNEL_ID
        if not key or not channel:
            raise CommandError("Set YOUTUBE_API_KEY and YOUTUBE_CHANNEL_ID in .env")
        uploads = "UU" + channel[2:] if channel.startswith("UC") else None
        if not uploads:
            raise CommandError("YOUTUBE_CHANNEL_ID must start with UC")
        params = urllib.parse.urlencode({"part": "snippet", "playlistId": uploads, "maxResults": min(opts["max"], 50), "key": key})
        with urllib.request.urlopen(f"https://www.googleapis.com/youtube/v3/playlistItems?{params}") as r:
            data = json.load(r)
        created = 0
        for item in data.get("items", []):
            sn = item["snippet"]
            vid = sn["resourceId"]["videoId"]
            _, new = Video.objects.get_or_create(youtube_id=vid, defaults={
                "title": sn["title"][:200], "description": sn.get("description", ""),
                "published_at": parse_datetime(sn["publishedAt"]),
            })
            created += new
        self.stdout.write(self.style.SUCCESS(f"Imported {created} new video(s)."))
