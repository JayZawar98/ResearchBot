import logging
from typing import List
from collectors.base import RawItem
from storage.db import SessionLocal
from storage.models import Report

logger = logging.getLogger(__name__)

def dedup_and_filter(raw_items: List[RawItem]) -> List[RawItem]:
    """
    1. Removes duplicates based on item_hash (comparing against DB).
    2. Applies basic heuristic filters (e.g., too short, low signal).
    """
    if not raw_items:
        return []

    filtered = []
    
    with SessionLocal() as db:
        for item in raw_items:
            # 1. Deduplication
            existing = db.query(Report).filter(Report.item_hash == item.item_hash).first()
            if existing:
                continue
                
            # 2. Heuristic Filtering
            if not item.title and not item.content:
                continue
                
            # Could add more filters here, e.g. text length, banned words, etc.
            
            filtered.append(item)
            
    logger.info(f"Deduped and filtered {len(raw_items)} down to {len(filtered)} items.")
    return filtered
