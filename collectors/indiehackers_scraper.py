import httpx
import logging
from xml.etree import ElementTree as ET
from collectors.base import BaseCollector, RawItem

logger = logging.getLogger(__name__)

RSS_URL = "https://www.indiehackers.com/feed.xml"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}

class IndieHackersScraper(BaseCollector):
    def __init__(self):
        super().__init__()

    def collect(self) -> list[RawItem]:
        items = []
        try:
            with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=15.0) as client:
                response = client.get(RSS_URL)
                response.raise_for_status()

            root = ET.fromstring(response.content)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            channel = root.find("channel")
            if channel is None:
                logger.warning("IndieHackers RSS: no <channel> found.")
                return []

            for entry in channel.findall("item")[:20]:
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = (entry.findtext("description") or "").strip()
                # Strip HTML tags from description
                import re
                desc = re.sub(r"<[^>]+>", "", desc)

                if not title:
                    continue

                items.append(RawItem(
                    source="IndieHackers",
                    title=title,
                    content=desc[:1000],
                    url=link,
                ))

        except Exception as e:
            logger.error(f"IndieHackers RSS failed: {e}")

        logger.info(f"IndieHackers collected {len(items)} items.")
        return items


def collect() -> list[RawItem]:
    return IndieHackersScraper().safe_collect()
