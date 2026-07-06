import httpx
import logging
from bs4 import BeautifulSoup
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}

# G2 category pages relevant to creator economy / SaaS
CATEGORY_URLS = [
    ("https://www.g2.com/categories/content-creation", "content creation"),
    ("https://www.g2.com/categories/social-media-management", "social media management"),
    ("https://www.g2.com/categories/video-editing", "video editing"),
    ("https://www.g2.com/categories/email-marketing", "email marketing"),
]

class G2Scraper(BaseCollector):
    def __init__(self):
        super().__init__()

    def collect(self) -> list[RawItem]:
        items = []
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=20.0) as client:
            for url, category in CATEGORY_URLS:
                try:
                    response = client.get(url)
                    if response.status_code == 403:
                        logger.warning(f"G2 blocked for {category} (403). Skipping.")
                        continue
                    response.raise_for_status()

                    soup = BeautifulSoup(response.text, "html.parser")

                    # Extract product cards with their ratings/reviews
                    cards = soup.select("div.product-card, div[data-product-card], li.product__listing")
                    if not cards:
                        # Fallback: grab any heading + paragraph combos
                        cards = soup.select("div.paper, div.product")

                    for card in cards[:10]:
                        name = card.select_one("div.product-name, h3, h2, [itemprop='name']")
                        desc = card.select_one("p, div.product-description, div[itemprop='description']")
                        link_el = card.select_one("a[href]")

                        title = name.get_text(strip=True) if name else ""
                        content = desc.get_text(strip=True) if desc else ""
                        link = link_el["href"] if link_el else url
                        if link.startswith("/"):
                            link = f"https://www.g2.com{link}"

                        if not title:
                            continue

                        items.append(RawItem(
                            source="G2",
                            title=f"[{category}] {title}",
                            content=content[:800],
                            url=link,
                            metadata={"category": category}
                        ))

                except Exception as e:
                    logger.error(f"G2 scrape failed for {category}: {e}")

        logger.info(f"G2 collected {len(items)} items.")
        return items


def collect() -> list[RawItem]:
    return G2Scraper().safe_collect()
