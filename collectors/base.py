from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime
import hashlib
import logging

logger = logging.getLogger(__name__)

class RawItem:
    def __init__(self, source: str, title: str, content: str, url: str, published_at: datetime = None, author: str = None, metadata: dict = None):
        self.source = source
        self.title = title
        self.content = content
        self.url = url
        self.published_at = published_at or datetime.utcnow()
        self.author = author
        self.metadata = metadata or {}
        
        # Create a unique hash for deduplication (based on URL or title+source)
        hash_string = f"{source}::{url if url else title}"
        self.item_hash = hashlib.sha256(hash_string.encode('utf-8')).hexdigest()

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "title": self.title,
            "content": self.content,
            "url": self.url,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "author": self.author,
            "metadata": self.metadata,
            "item_hash": self.item_hash
        }

class BaseCollector(ABC):
    def __init__(self):
        self.name = self.__class__.__name__.replace("Collector", "").lower()

    @abstractmethod
    def collect(self) -> List[RawItem]:
        """Collect items from the source and return a list of RawItems."""
        pass
        
    def safe_collect(self) -> List[RawItem]:
        """Wrapper to catch exceptions and prevent one failing source from bringing down the run."""
        try:
            logger.info(f"Starting collection from {self.name}...")
            items = self.collect()
            logger.info(f"Collected {len(items)} items from {self.name}.")
            return items
        except Exception as e:
            logger.error(f"Error collecting from {self.name}: {e}")
            return []
