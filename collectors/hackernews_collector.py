import httpx
import logging
import asyncio
from datetime import datetime
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class HackerNewsCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.algolia_api = "https://hn.algolia.com/api/v1/search_by_date"
        # Search for queries relevant to gaps/trends
        self.queries = [
            '"wish there was"',
            '"building a"',
            'Show HN',
            'Ask HN: Who is hiring?',
            'Ask HN: Freelancer'
        ]
        
    def collect(self) -> list[RawItem]:
        items = []
        
        # We use sync httpx in collect, though it could be async.
        # Since we're running it in a background thread or async loop later, it's fine.
        with httpx.Client() as client:
            for query in self.queries:
                try:
                    response = client.get(
                        self.algolia_api,
                        params={"query": query, "tags": "story", "hitsPerPage": 10},
                        timeout=10.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    for hit in data.get("hits", []):
                        # Filter out very short posts if it's a text post
                        story_text = hit.get("story_text", "") or ""
                        title = hit.get("title", "") or ""
                        
                        item = RawItem(
                            source="Hacker News",
                            title=title,
                            content=story_text if story_text else "External Link",
                            url=f"https://news.ycombinator.com/item?id={hit['objectID']}",
                            published_at=datetime.fromtimestamp(hit.get("created_at_i", 0)),
                            author=hit.get("author", "unknown"),
                            metadata={
                                "points": hit.get("points", 0),
                                "num_comments": hit.get("num_comments", 0),
                                "external_url": hit.get("url")
                            }
                        )
                        items.append(item)
                except Exception as e:
                    logger.error(f"HN API failed for query '{query}': {e}")
                    
        return items

def collect() -> list[RawItem]:
    return HackerNewsCollector().safe_collect()
