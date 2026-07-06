import logging
from datetime import datetime
from pytrends.request import TrendReq
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class GoogleTrendsCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.pytrends = TrendReq(hl='en-US', tz=360)
        
    def collect(self) -> list[RawItem]:
        items = []
        try:
            # We fetch today's trending searches
            trending = self.pytrends.trending_searches(pn='united_states')
            
            for index, row in trending.iterrows():
                query = row[0]
                
                # We can't always know if a trend is a gap, but the LLM will decide
                item = RawItem(
                    source="Google Trends",
                    title=f"Trending: {query}",
                    content=f"'{query}' is currently trending in search. Could indicate emerging consumer interest or a new market trend.",
                    url=f"https://trends.google.com/trends/explore?q={query}",
                    published_at=datetime.utcnow(),
                    metadata={"query": query, "rank": index + 1}
                )
                items.append(item)
                
        except Exception as e:
            logger.error(f"Google Trends failed: {e}")
            
        return items

def collect() -> list[RawItem]:
    return GoogleTrendsCollector().safe_collect()
