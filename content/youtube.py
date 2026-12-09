"""YouTube Data API helper used by the admin button and the sync_youtube command."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.utils.dateparse import parse_datetime

from .models import Video


class YouTubeSyncError(Exception):
    pass


_DURATION = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def parse_duration(value):
    """ISO 8601 duration like PT1M5S -> seconds. Returns 0 if unknown."""
    m = _DURATION.match(value or "")
    if not m:
        return 0
    d, h, mi, sec = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + sec


def _get(path, params):
    url = f"https://www.googleapis.com/youtube/v3/{path}?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e)["error"]["message"]
        except Exception:
            msg = e.reason
        raise YouTubeSyncError(f"YouTube API error {e.code}: {msg}") from e
    except urllib.error.URLError as e:
        raise YouTubeSyncError(f"Could not reach YouTube: {e.reason}") from e


def _durations(ids, key):
    """Return {video_id: seconds} for up to 50 ids (1 quota unit)."""
    if not ids:
        return {}
    data = _get("videos", {"part": "contentDetails", "id": ",".join(ids), "key": key})
    return {i["id"]: parse_duration(i.get("contentDetails", {}).get("duration")) for i in data.get("items", [])}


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
        data = _get("playlistItems", params)

        items = []
        for item in data.get("items", []):
            sn = item["snippet"]
            vid = sn.get("resourceId", {}).get("videoId")
            if vid and sn.get("title") not in ("Private video", "Deleted video"):
                items.append((vid, sn))

        # Only look up the length of videos we do not have yet, so a Short/Video setting
        # that you corrected by hand in the admin is never overwritten.
        known = set(Video.objects.filter(youtube_id__in=[v for v, _ in items]).values_list("youtube_id", flat=True))
        lengths = _durations([v for v, _ in items if v not in known], key)

        for vid, sn in items:
            seconds = lengths.get(vid, 0)
            _, is_new = Video.objects.get_or_create(youtube_id=vid, defaults={
                "title": sn["title"][:200],
                "description": sn.get("description", ""),
                "published_at": parse_datetime(sn["publishedAt"]),
                "is_short": 0 < seconds <= settings.YOUTUBE_SHORT_MAX_SECONDS,
            })
            created += is_new
            existing += (not is_new)
        remaining -= len(data.get("items", []))
        token = data.get("nextPageToken")
        if not token or not data.get("items"):
            break
    return created, existing
