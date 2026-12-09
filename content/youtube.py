"""YouTube Data API helper used by the admin button and the sync_youtube command."""
import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.utils.dateparse import parse_datetime

from .models import Video


class YouTubeSyncError(Exception):
    pass


def sync_channel(max_videos=50):
    """Import the channel's latest uploads. Returns (created, already_had)."""
    key, channel = settings.YOUTUBE_API_KEY, settings.YOUTUBE_CHANNEL_ID
    if not key or not channel:
        raise YouTubeSyncError("Set YOUTUBE_API_KEY and YOUTUBE_CHANNEL_ID in the environment variables first.")
    if not channel.startswith("UC"):
        raise YouTubeSyncError("YOUTUBE_CHANNEL_ID must be the channel ID that starts with UC, not the @handle.")
    uploads = "UU" + channel[2:]  # the channel's "uploads" playlist

    created = existing = 0
    token = None
    remaining = max(1, int(max_videos))
    while remaining > 0:
        params = {"part": "snippet", "playlistId": uploads, "maxResults": min(remaining, 50), "key": key}
        if token:
            params["pageToken"] = token
        url = "https://www.googleapis.com/youtube/v3/playlistItems?" + urllib.parse.urlencode(params)
        try:
            with urllib.request.urlopen(url, timeout=20) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as e:
            try:
                msg = json.load(e)["error"]["message"]
            except Exception:
                msg = e.reason
            raise YouTubeSyncError(f"YouTube API error {e.code}: {msg}") from e
        except urllib.error.URLError as e:
            raise YouTubeSyncError(f"Could not reach YouTube: {e.reason}") from e

        for item in data.get("items", []):
            sn = item["snippet"]
            vid = sn.get("resourceId", {}).get("videoId")
            if not vid or sn.get("title") in ("Private video", "Deleted video"):
                continue
            _, is_new = Video.objects.get_or_create(youtube_id=vid, defaults={
                "title": sn["title"][:200],
                "description": sn.get("description", ""),
                "published_at": parse_datetime(sn["publishedAt"]),
            })
            created += is_new
            existing += (not is_new)
        remaining -= len(data.get("items", []))
        token = data.get("nextPageToken")
        if not token or not data.get("items"):
            break
    return created, existing
