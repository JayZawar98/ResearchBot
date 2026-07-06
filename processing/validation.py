import logging
import json
from config import settings
from storage.db import SessionLocal
from storage.models import Report

logger = logging.getLogger(__name__)

def validate_and_route(report_data: dict) -> dict:
    """
    Applies the confidence threshold, routes the report, and saves to DB.
    Returns a dict with routing info.
    """
    score = report_data.get("confidence_score", 0)
    
    # Normalise: LLMs sometimes return 0.0–1.0 instead of 0–100
    if isinstance(score, float) and score <= 1.0:
        score = int(score * 100)
    else:
        score = int(score)
    report_data["confidence_score"] = score
    
    if score >= settings.CONFIDENCE_SEND_THRESHOLD:
        status = "sent"
    elif score >= settings.CONFIDENCE_REVIEW_THRESHOLD:
        status = "pending"
    else:
        status = "discarded"
        
    # Save to SQLite — skip gracefully if already exists (duplicate run)
    try:
        with SessionLocal() as db:
            existing = db.query(Report).filter(
                Report.item_hash == report_data.get("_raw_item_hash")
            ).first()
            if existing:
                logger.debug(f"Report already in DB, skipping save: {report_data.get('_raw_item_hash')}")
                return {"status": status, "report_data": report_data}
                
            db_report = Report(
                item_hash=report_data.get("_raw_item_hash"),
                source=report_data.get("_raw_source", "Unknown"),
                domain=report_data.get("domain"),
                issue_identified=report_data.get("issue_identified"),
                justification=report_data.get("justification"),
                proposed_solution=report_data.get("proposed_solution"),
                existing_alternatives=report_data.get("existing_alternatives"),
                differentiation=report_data.get("differentiation"),
                requirements=report_data.get("requirements"),
                scalability=report_data.get("scalability"),
                confidence_score=score,
                signal_type=report_data.get("signal_type", "gap"),
                status=status,
                references_json=json.dumps(
                    report_data.get("references") or report_data.get("source_links", [])
                )
            )
            db.add(db_report)
            db.commit()
    except Exception as e:
        logger.error(f"Failed saving report to DB: {e}")
        
    return {"status": status, "report_data": report_data}
