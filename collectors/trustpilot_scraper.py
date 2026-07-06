import httpx
import logging
from bs4 import BeautifulSoup
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Trustpilot category search pages for creator economy tools
CATEGORY_URLS = [
    ("https://www.trustpilot.com/categories/media_production", "media production"),
    ("https://www.trustpilot.com/categories/marketing_advertising", "marketing & advertising"),
    ("https://www.trustpilot.com/categories/computer_software", "software"),
]

class TrustpilotScraper(BaseCollector):
    def __init__(self):
        super().__init__()

    def collect(self) -> list[RawItem]:
        items = []
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=20.0) as client:
            for url, category in CATEGORY_URLS:
                try:
                    response = client.get(url)
                    if response.status_code in (403, 429):
                        logger.warning(f"Trustpilot blocked for {category} ({response.status_code}). Skipping.")
                        continue
                    response.raise_for_status()

                    soup = BeautifulSoup(response.text, "html.parser")

                    # Trustpilot company cards
                    cards = soup.select(
                        "div[data-business-unit-card], "
                        "article[data-business-unit], "
                        "div.businessUnitResultItem, "
                        "a[data-business-unit-display-name]"
                    )
                    if not cards:
                        # Fallback selectors
                        cards = soup.select("div.card-content, section.category-business")

                    for card in cards[:10]:
                        name_el = card.select_one(
                            "p[data-business-unit-display-name], "
                            "h3, h2, span.display-name"
                        )
                        review_el = card.select_one(
                            "p.review-info__body, "
                            "div.typography__body, "
                            "span[data-service-review-text]"
                        )
                        link_el = card.select_one("a[href]")

                        title = name_el.get_text(strip=True) if name_el else ""
                        content = review_el.get_text(strip=True) if review_el else ""
                        link = link_el["href"] if link_el else url
                        if link.startswith("/"):
                            link = f"https://www.trustpilot.com{link}"

                        if not title:
                            continue

                        items.append(RawItem(
                            source="Trustpilot",
                            title=f"[{category}] {title}",
                            content=content[:800],
                            url=link,
                            metadata={"category": category}
                        ))

                except Exception as e:
                    logger.error(f"Trustpilot scrape failed for {category}: {e}")

        logger.info(f"Trustpilot collected {len(items)} items.")
        return items


def collect() -> list[RawItem]:
    return TrustpilotScraper().safe_collect()
