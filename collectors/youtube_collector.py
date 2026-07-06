import httpx
import logging
from config import settings
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEO_URL = "https://www.googleapis.com/youtube/v3/videos"

# Targeted queries for creator pain points
QUERIES = [
    "creator economy problems 2024",
    "content monetization tools missing features",
    "why I quit YouTube monetization",
    "content creator pain points",
    "YouTube creator frustrations",
    "newsletter creator tools wish",
    "podcaster problems",
]

class YouTubeCollector(BaseCollector):
    def __init__(self):
        super().__init__()

    def collect(self) -> list[RawItem]:
        if not settings.YOUTUBE_API_KEY:
            logger.warning("YouTube API key missing (YOUTUBE_API_KEY). Skipping.")
            return []

        items = []
        with httpx.Client(timeout=15.0) as client:
            for query in QUERIES:
                try:
                    # Search for relevant videos
                    search_resp = client.get(
                        YOUTUBE_SEARCH_URL,
                        params={
                            "part": "snippet",
                            "q": query,
                            "type": "video",
                            "order": "relevance",
                            "maxResults": 5,
                            "relevanceLanguage": "en",
                            "key": settings.YOUTUBE_API_KEY,
                        }
                    )
                    search_resp.raise_for_status()
                    search_data = search_resp.json()

                    video_ids = [
                        item["id"]["videoId"]
                        for item in search_data.get("items", [])
                        if item.get("id", {}).get("videoId")
                    ]

                    if not video_ids:
                        continue

                    # Get video stats + description for richer content
                    stats_resp = client.get(
                        YOUTUBE_VIDEO_URL,
                        params={
                            "part": "snippet,statistics",
                            "id": ",".join(video_ids),
                            "key": settings.YOUTUBE_API_KEY,
                        }
                    )
                    stats_resp.raise_for_status()
                    stats_data = stats_resp.json()

                    for video in stats_data.get("items", []):
                        snippet = video.get("snippet", {})
                        stats = video.get("statistics", {})
                        video_id = video.get("id", "")

                        title = snippet.get("title", "")
                        description = snippet.get("description", "")[:800]
                        channel = snippet.get("channelTitle", "")
                        view_count = stats.get("viewCount", "0")
                        comment_count = stats.get("commentCount", "0")

                        if not title:
                            continue

                        content = (
                            f"Channel: {channel}\n"
                            f"Views: {view_count} | Comments: {comment_count}\n"
                            f"Description: {description}"
                        )

                        items.append(RawItem(
                            source="YouTube",
                            title=title,
                            content=content,
                            url=f"https://www.youtube.com/watch?v={video_id}",
                            metadata={
                                "channel": channel,
                                "view_count": view_count,
                                "comment_count": comment_count,
                                "query": query,
                            }
                        ))

                except Exception as e:
                    logger.error(f"YouTube collector failed for query '{query}': {e}")

        logger.info(f"YouTube collected {len(items)} items.")
        return items


def collect() -> list[RawItem]:
    return YouTubeCollector().safe_collect()
