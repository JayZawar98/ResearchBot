import logging
import os
from typing import Optional, Dict
from collectors.base import RawItem
from processing.llm import get_llm_provider

logger = logging.getLogger(__name__)

# Load the system prompts
PROMPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts")
CLASSIFICATION_PROMPT_PATH = os.path.join(PROMPTS_DIR, "classification_prompt.txt")
SYNTHESIS_PROMPT_PATH = os.path.join(PROMPTS_DIR, "synthesis_prompt.txt")

try:
    with open(CLASSIFICATION_PROMPT_PATH, "r", encoding="utf-8") as f:
        CLASSIFICATION_PROMPT = f.read()
    with open(SYNTHESIS_PROMPT_PATH, "r", encoding="utf-8") as f:
        SYNTHESIS_PROMPT = f.read()
except FileNotFoundError as e:
    logger.error(f"Prompts not found: {e}. LLM analysis will fail.")
    CLASSIFICATION_PROMPT = ""
    SYNTHESIS_PROMPT = ""

async def analyze(item: RawItem) -> Optional[Dict]:
    """
    Sends the item content to the LLM to analyze for gaps/trends.
    Uses a two-stage approach:
    1. Fast classification (ACCEPT/REJECT)
    2. Deep synthesis (Full JSON report)
    Returns the parsed JSON dict if it matches criteria, or None if it fails/rejected.
    """
    if not CLASSIFICATION_PROMPT or not SYNTHESIS_PROMPT:
        return None
        
    llm = get_llm_provider()
    
    # Prepare the content for the LLM
    content_payload = f"Source: {item.source}\nTitle: {item.title}\nURL: {item.url}\n\nContent:\n{item.content}"
    
    try:
        # STAGE 1: Classification
        class_result = await llm.analyze(CLASSIFICATION_PROMPT, content_payload)
        
        if not class_result:
            return None
            
        verdict = class_result.get("verdict", "").upper()
        if verdict != "ACCEPT":
            # logger.debug(f"Item rejected by Stage 1: {item.url} - {class_result.get('reasoning_summary')}")
            return None
            
        # STAGE 2: Synthesis
        # logger.debug(f"Item accepted by Stage 1, proceeding to Synthesis: {item.url}")
        report_data = await llm.analyze(SYNTHESIS_PROMPT, content_payload)
        
        if report_data:
            # Inject raw item info back into the report
            report_data["_raw_item_hash"] = item.item_hash
            report_data["_raw_source"] = item.source
            
            # Ensure source_links is a list
            if "source_links" not in report_data:
                report_data["source_links"] = []
            if item.url and item.url not in report_data["source_links"]:
                report_data["source_links"].append(item.url)
                
            return report_data
            
    except Exception as e:
        logger.error(f"Analysis failed for item {item.item_hash}: {e}")
        
    return None
