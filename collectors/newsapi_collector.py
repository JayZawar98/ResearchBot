import httpx
import logging
from datetime import datetime
from config import settings
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class NewsAPICollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.api_url = "https://newsapi.org/v2/everything"
        self.queries = [
            "creator economy",
            "content monetization",
            "startup pain points",
            "SaaS gap",
            "emerging tech trend"
        ]
        
    def collect(self) -> list[RawItem]:
        if not settings.NEWSAPI_KEY:
            logger.warning("NewsAPI key missing. Skipping.")
            return []

        items = []
        
        with httpx.Client() as client:
            for query in self.queries:
                try:
                    response = client.get(
                        self.api_url,
                        params={
                            "q": query,
                            "sortBy": "publishedAt",
                            "language": "en",
                            "apiKey": settings.NEWSAPI_KEY,
                            "pageSize": 10
                        },
                        timeout=10.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    for article in data.get("articles", []):
                        if article.get("title") == "[Removed]" or not article.get("content"):
                            continue
                            
                        item = RawItem(
                            source="NewsAPI",
                            title=article.get("title", ""),
                            content=f"{article.get('description', '')}\n\n{article.get('content', '')}",
                            url=article.get("url", ""),
                            published_at=datetime.fromisoformat(article.get("publishedAt").replace("Z", "+00:00")),
                            author=article.get("author", "unknown"),
                            metadata={
                                "source_name": article.get("source", {}).get("name")
                            }
                        )
                        items.append(item)
                except Exception as e:
                    logger.error(f"NewsAPI failed for query '{query}': {e}")
                    
        return items

def collect() -> list[RawItem]:
    return NewsAPICollector().safe_collect()
