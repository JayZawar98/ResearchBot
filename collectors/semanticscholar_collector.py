import httpx
import logging
from datetime import datetime
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class SemanticScholarCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.api_url = "https://api.semanticscholar.org/graph/v1/paper/search"
        self.queries = ["creator economy", "monetization platform", "digital creator"]
        
    def collect(self) -> list[RawItem]:
        items = []
        with httpx.Client() as client:
            for query in self.queries:
                try:
                    response = client.get(
                        self.api_url,
                        params={
                            "query": query,
                            "limit": 5,
                            "fields": "title,abstract,url,year,authors"
                        },
                        timeout=10.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    for paper in data.get("data", []):
                        if not paper.get("abstract"):
                            continue
                            
                        item = RawItem(
                            source="Semantic Scholar",
                            title=paper.get("title", ""),
                            content=paper.get("abstract", ""),
                            url=paper.get("url") or f"https://www.semanticscholar.org/paper/{paper.get('paperId')}",
                            published_at=datetime(paper.get("year", datetime.utcnow().year), 1, 1) if paper.get("year") else datetime.utcnow()
                        )
                        items.append(item)
                        
                except Exception as e:
                    logger.error(f"Semantic Scholar API failed for query '{query}': {e}")
                    
        return items

def collect() -> list[RawItem]:
    return SemanticScholarCollector().safe_collect()
