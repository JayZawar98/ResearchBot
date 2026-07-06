import httpx
import logging
from bs4 import BeautifulSoup
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Capterra category pages relevant to our domain
CATEGORY_URLS = [
    ("https://www.capterra.com/content-marketing-software/", "content marketing"),
    ("https://www.capterra.com/social-media-marketing-software/", "social media marketing"),
    ("https://www.capterra.com/video-editing-software/", "video editing"),
    ("https://www.capterra.com/email-marketing-software/", "email marketing"),
]

class CapterraScraper(BaseCollector):
    def __init__(self):
        super().__init__()

    def collect(self) -> list[RawItem]:
        items = []
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=20.0) as client:
            for url, category in CATEGORY_URLS:
                try:
                    response = client.get(url)
                    if response.status_code in (403, 429):
                        logger.warning(f"Capterra blocked for {category} ({response.status_code}). Skipping.")
                        continue
                    response.raise_for_status()

                    soup = BeautifulSoup(response.text, "html.parser")

                    # Capterra product listing cards
                    cards = soup.select("div[data-testid='product-card'], article.product-listing, div.product-listing-card")
                    if not cards:
                        cards = soup.select("div.listing-card, div.card")

                    for card in cards[:10]:
                        name = card.select_one("h3, h2, a.product-name, div.product-name")
                        desc = card.select_one("p.product-description, p, div.description")
                        link_el = card.select_one("a[href]")

                        title = name.get_text(strip=True) if name else ""
                        content = desc.get_text(strip=True) if desc else ""
                        link = link_el["href"] if link_el else url
                        if link.startswith("/"):
                            link = f"https://www.capterra.com{link}"

                        if not title:
                            continue

                        items.append(RawItem(
                            source="Capterra",
                            title=f"[{category}] {title}",
                            content=content[:800],
                            url=link,
                            metadata={"category": category}
                        ))

                except Exception as e:
                    logger.error(f"Capterra scrape failed for {category}: {e}")

        logger.info(f"Capterra collected {len(items)} items.")
        return items


def collect() -> list[RawItem]:
    return CapterraScraper().safe_collect()
