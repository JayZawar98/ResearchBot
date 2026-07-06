import httpx
import logging
from datetime import datetime
from config import settings
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

class FredCollector(BaseCollector):
    def __init__(self):
        super().__init__()
        self.api_url = "https://api.stlouisfed.org/fred/series/observations"
        # Track something relevant, e.g. self-employment or retail sales, just as an example
        self.series_ids = ["LNS12027714"] # Example: Unincorporated self-employed workers
        
    def collect(self) -> list[RawItem]:
        if not settings.FRED_API_KEY:
            logger.warning("FRED API key missing. Skipping.")
            return []

        items = []
        with httpx.Client() as client:
            for series_id in self.series_ids:
                try:
                    response = client.get(
                        self.api_url,
                        params={
                            "series_id": series_id,
                            "api_key": settings.FRED_API_KEY,
                            "file_type": "json",
                            "sort_order": "desc",
                            "limit": 1
                        },
                        timeout=10.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    observations = data.get("observations", [])
                    if observations:
                        latest = observations[0]
                        value = latest.get("value")
                        date_str = latest.get("date")
                        
                        content = f"Latest observation for {series_id} on {date_str} is {value}. This macroeconomic shift might indicate a trend."
                        
                        item = RawItem(
                            source="FRED",
                            title=f"Economic Indicator Update: {series_id}",
                            content=content,
                            url=f"https://fred.stlouisfed.org/series/{series_id}",
                            published_at=datetime.strptime(date_str, "%Y-%m-%d"),
                            metadata={"value": value}
                        )
                        items.append(item)
                        
                except Exception as e:
                    logger.error(f"FRED API failed for series '{series_id}': {e}")
                    
        return items

def collect() -> list[RawItem]:
    return FredCollector().safe_collect()
