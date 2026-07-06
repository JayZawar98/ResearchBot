import httpx
import logging
from datetime import datetime
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class USPTOCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        # PatentsView API for recent patents matching keywords
        self.api_url = "https://api.patentsview.org/patents/query"
        # We query for patents related to software, platform, creator
        
    def collect(self) -> list[RawItem]:
        items = []
        
        query = {
            "_and": [
                {"_gte": {"patent_date": "2024-01-01"}},
                {"_text_any": {"patent_abstract": "creator monetization platform software"}}
            ]
        }
        
        fields = ["patent_number", "patent_title", "patent_abstract", "patent_date"]
        
        with httpx.Client() as client:
            try:
                response = client.post(
                    self.api_url,
                    json={"q": query, "f": fields},
                    timeout=15.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    patents = data.get("patents", [])
                    
                    for p in patents:
                        item = RawItem(
                            source="USPTO",
                            title=p.get("patent_title", ""),
                            content=p.get("patent_abstract", ""),
                            url=f"https://patents.google.com/patent/US{p.get('patent_number')}",
                            published_at=datetime.strptime(p.get("patent_date", "2024-01-01"), "%Y-%m-%d")
                        )
                        items.append(item)
            except Exception as e:
                logger.error(f"USPTO API failed: {e}")
                
        return items

def collect() -> list[RawItem]:
    return USPTOCollector().safe_collect()
