import httpx
import logging
from datetime import datetime
from config import settings
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class ProductHuntCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.api_url = "https://api.producthunt.com/v2/api/graphql"
        
    def collect(self) -> list[RawItem]:
        if not settings.PRODUCTHUNT_TOKEN:
            logger.warning("Product Hunt API token missing. Skipping.")
            return []

        query = """
        query {
          posts(first: 20) {
            edges {
              node {
                id
                name
                tagline
                description
                url
                createdAt
                votesCount
                website
              }
            }
          }
        }
        """

        headers = {
            "Authorization": f"Bearer {settings.PRODUCTHUNT_TOKEN}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        items = []
        with httpx.Client() as client:
            try:
                response = client.post(
                    self.api_url,
                    json={"query": query},
                    headers=headers,
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                posts = data.get("data", {}).get("posts", {}).get("edges", [])
                
                for post_edge in posts:
                    node = post_edge.get("node", {})
                    
                    desc = node.get("description") or ""
                    tagline = node.get("tagline") or ""
                    
                    item = RawItem(
                        source="Product Hunt",
                        title=node.get("name", "Unknown Product"),
                        content=f"Tagline: {tagline}\n\nDescription: {desc}",
                        url=node.get("url", ""),
                        published_at=datetime.fromisoformat(node.get("createdAt").replace("Z", "+00:00")),
                        metadata={
                            "votesCount": node.get("votesCount", 0),
                            "website": node.get("website")
                        }
                    )
                    items.append(item)
                    
            except Exception as e:
                logger.error(f"Product Hunt API failed: {e}")
                
        return items

def collect() -> list[RawItem]:
    return ProductHuntCollector().safe_collect()
