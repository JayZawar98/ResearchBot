import httpx
import logging
from datetime import datetime
import xml.etree.ElementTree as ET
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class ArxivCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.api_url = "http://export.arxiv.org/api/query"
        self.queries = ["creator economy", "content monetization", "generative ai monetization"]
        
    def collect(self) -> list[RawItem]:
        items = []
        
        with httpx.Client() as client:
            for query in self.queries:
                try:
                    response = client.get(
                        self.api_url,
                        params={
                            "search_query": f"all:{query}",
                            "start": 0,
                            "max_results": 5,
                            "sortBy": "submittedDate",
                            "sortOrder": "descending"
                        },
                        timeout=10.0
                    )
                    response.raise_for_status()
                    
                    root = ET.fromstring(response.text)
                    ns = {"atom": "http://www.w3.org/2005/Atom"}
                    
                    for entry in root.findall("atom:entry", ns):
                        title = entry.find("atom:title", ns).text.strip() if entry.find("atom:title", ns) is not None else ""
                        summary = entry.find("atom:summary", ns).text.strip() if entry.find("atom:summary", ns) is not None else ""
                        link = entry.find("atom:id", ns).text.strip() if entry.find("atom:id", ns) is not None else ""
                        published = entry.find("atom:published", ns).text.strip() if entry.find("atom:published", ns) is not None else None
                        
                        published_at = datetime.fromisoformat(published.replace("Z", "+00:00")) if published else datetime.utcnow()
                        
                        item = RawItem(
                            source="arXiv",
                            title=title,
                            content=summary,
                            url=link,
                            published_at=published_at
                        )
                        items.append(item)
                        
                except Exception as e:
                    logger.error(f"arXiv API failed for query '{query}': {e}")
                    
        return items

def collect() -> list[RawItem]:
    return ArxivCollector().safe_collect()
