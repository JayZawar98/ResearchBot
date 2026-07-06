import httpx
import logging
from config import settings
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

SERPER_URL = "https://google.serper.dev/search"

# Google search queries for finding underserved gaps
QUERIES = [
    "creator economy tools \"no good solution\" OR \"wish there was\" 2024",
    "content creator software \"biggest problem\" OR \"frustration\" 2024",
    "newsletter monetization \"missing feature\" OR \"doesn't support\"",
    "YouTube creator tools gaps 2024",
    "\"indie creator\" tools alternatives 2024",
    "podcast creator monetization pain points",
    "content monetization \"no one has built\" OR \"why is there no\"",
]

class SerperCollector(BaseCollector):
    def __init__(self):
        super().__init__()

    def collect(self) -> list[RawItem]:
        if not settings.SERPER_API_KEY:
            logger.warning("Serper API key missing (SERPER_API_KEY). Skipping.")
            return []

        items = []
        headers = {
            "X-API-KEY": settings.SERPER_API_KEY,
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=15.0) as client:
            for query in QUERIES:
                try:
                    response = client.post(
                        SERPER_URL,
                        headers=headers,
                        json={"q": query, "num": 5}
                    )
                    response.raise_for_status()
                    data = response.json()

                    # Process organic search results
                    for result in data.get("organic", [])[:5]:
                        title = result.get("title", "")
                        snippet = result.get("snippet", "")
                        link = result.get("link", "")

                        if not title or not snippet:
                            continue

                        items.append(RawItem(
                            source="Google (Serper)",
                            title=title,
                            content=f"Search query: {query}\n\n{snippet}",
                            url=link,
                            metadata={"query": query}
                        ))

                    # Process "People Also Ask" for deeper signal
                    for paa in data.get("peopleAlsoAsk", [])[:3]:
                        question = paa.get("question", "")
                        snippet = paa.get("snippet", "")
                        link = paa.get("link", "")

                        if not question:
                            continue

                        items.append(RawItem(
                            source="Google (Serper)",
                            title=f"[People Ask] {question}",
                            content=snippet or question,
                            url=link or "",
                            metadata={"type": "people_also_ask", "query": query}
                        ))

                except Exception as e:
                    logger.error(f"Serper collector failed for query '{query}': {e}")

        logger.info(f"Serper (Google Search) collected {len(items)} items.")
        return items


def collect() -> list[RawItem]:
    return SerperCollector().safe_collect()
