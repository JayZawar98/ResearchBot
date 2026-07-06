import asyncio
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from config import settings
from collectors.reddit_collector import collect as collect_reddit
from collectors.hackernews_collector import collect as collect_hn
from collectors.producthunt_collector import collect as collect_ph
from collectors.newsapi_collector import collect as collect_news
from collectors.googletrends_collector import collect as collect_trends
from collectors.arxiv_collector import collect as collect_arxiv
from collectors.semanticscholar_collector import collect as collect_semantic
from collectors.uspto_collector import collect as collect_uspto
from collectors.fred_collector import collect as collect_fred
from collectors.census_bls_collector import collect as collect_census
from collectors.indiehackers_scraper import collect as collect_indie
from collectors.g2_scraper import collect as collect_g2
from collectors.capterra_scraper import collect as collect_capterra
from collectors.trustpilot_scraper import collect as collect_trustpilot
from collectors.youtube_collector import collect as collect_youtube
from collectors.serper_collector import collect as collect_serper

from processing.dedup import dedup_and_filter
from processing.analysis import analyze
from processing.validation import validate_and_route
from delivery.telegram_bot import send_report, send_health_alert, send_error_alert

logger = logging.getLogger(__name__)

def start_scheduler():
    if not settings.AGENT_ENABLED:
        logger.warning("Agent is disabled (AGENT_ENABLED=false). Scheduler will not start.")
        return
        
    scheduler = BackgroundScheduler()
    # Main collection + analysis cycle (hourly)
    scheduler.add_job(run_cycle_sync, "interval", hours=settings.RUN_INTERVAL_HOURS)
    # 30-minute flush: delivers queued reports from the previous main cycle
    scheduler.add_job(flush_queued_sync, "interval", minutes=30)
    scheduler.start()
    logger.info(f"Scheduler started. Collection every {settings.RUN_INTERVAL_HOURS}h | Flush every 30min.")

def run_cycle_sync():
    asyncio.run(run_cycle())

async def run_cycle():
    if not settings.AGENT_ENABLED:
        logger.info("Agent is disabled. Skipping run.")
        return {"status": "disabled"}
        
    logger.info("Starting collection cycle...")
    
    try:
        # 1. Collection
        raw_items = (
            collect_reddit() +
            collect_hn() +
            collect_ph() +
            collect_news() +
            collect_trends() +
            collect_arxiv() +
            collect_semantic() +
            collect_uspto() +
            collect_fred() +
            collect_census() +
            collect_indie() +
            collect_g2() +
            collect_capterra() +
            collect_trustpilot() +
            collect_youtube() +
            collect_serper()
        )
        
        # 2. Dedup & Filter
        filtered = dedup_and_filter(raw_items)
        
        # 3. LLM Analysis
        reports = []
        # Process sequentially to avoid rate limits on LLM API
        for item in filtered:
            report = await analyze(item)
            if report:
                reports.append(report)
                
        # 4. Validation & Routing
        sent_count = 0
        queued_count = 0
        pending_count = 0
        discarded_count = 0
        failed_count = 0
        
        # Sort by confidence score descending — best opportunities first
        reports.sort(key=lambda r: r.get("confidence_score", 0), reverse=True)
        
        SEND_NOW_CAP = 5   # Deliver immediately this cycle
        QUEUE_CAP    = 5   # Hold for the 30-min flush job
        send_slot = 0
        queue_slot = 0
        
        for report in reports:
            route_info = validate_and_route(report)
            status = route_info["status"]
            
            if status == "sent":
                if send_slot < SEND_NOW_CAP:
                    success = await send_report(report)
                    if success:
                        sent_count += 1
                        send_slot += 1
                        await asyncio.sleep(3.5)  # Respect Telegram 20 msg/min limit
                    else:
                        failed_count += 1
                        logger.warning(f"Telegram delivery failed (score={report.get('confidence_score')}). Will retry next cycle.")
                elif queue_slot < QUEUE_CAP:
                    # Hold for 30-min flush
                    _mark_as_queued(report.get("_raw_item_hash"))
                    queued_count += 1
                    queue_slot += 1
                else:
                    # Beyond both caps — leave as pending for next main cycle
                    pending_count += 1
            elif status == "pending":
                pending_count += 1
            else:
                discarded_count += 1
                
        summary = (
            f"Cycle Complete!\n"
            f"📥 Collected: {len(raw_items)}\n"
            f"🧹 Post-filter: {len(filtered)}\n"
            f"🧠 Analyzed: {len(reports)}\n"
            f"🚀 Sent now: {sent_count}\n"
            f"⏳ Queued (30 min): {queued_count}\n"
            f"📂 Pending: {pending_count}\n"
            f"🗑 Discarded: {discarded_count}\n"
            f"❌ Failed (Telegram): {failed_count}"
        )
        logger.info(summary)
        await send_health_alert(summary)
        
        return {
            "collected": len(raw_items),
            "filtered": len(filtered),
            "analyzed": len(reports),
            "sent_now": sent_count,
            "queued": queued_count,
            "pending": pending_count,
            "discarded": discarded_count,
            "failed_telegram": failed_count
        }
        
    except Exception as e:
        logger.error(f"Error in run_cycle: {e}")
        await send_error_alert(str(e))
        return {"status": "error", "message": str(e)}


def _mark_as_queued(item_hash: str):
    """Update a report's status in the DB to 'queued' for the 30-min flush."""
    if not item_hash:
        return
    from storage.db import SessionLocal
    from storage.models import Report
    with SessionLocal() as db:
        report = db.query(Report).filter(Report.item_hash == item_hash).first()
        if report:
            report.status = "queued"
            db.commit()


def flush_queued_sync():
    asyncio.run(flush_queued_reports())


async def flush_queued_reports():
    """
    Delivers the next batch of 'queued' reports to Telegram.
    Triggered 30 minutes after the main cycle.
    """
    import json
    from storage.db import SessionLocal
    from storage.models import Report
    
    logger.info("Starting 30-min queued report flush...")
    
    with SessionLocal() as db:
        queued = (
            db.query(Report)
            .filter(Report.status == "queued")
            .order_by(Report.confidence_score.desc())
            .limit(5)
            .all()
        )
        
        if not queued:
            logger.info("No queued reports to flush.")
            return {"flushed": 0}
        
        flushed = 0
        for r in queued:
            report_dict = {
                "signal_type": r.signal_type,
                "domain": r.domain,
                "confidence_score": r.confidence_score,
                "issue_identified": r.issue_identified,
                "justification": r.justification,
                "proposed_solution": r.proposed_solution,
                "existing_alternatives": r.existing_alternatives,
                "differentiation": r.differentiation,
                "requirements": r.requirements,
                "scalability": r.scalability,
                "references": json.loads(r.references_json or "[]"),
            }
            success = await send_report(report_dict)
            if success:
                r.status = "sent"
                flushed += 1
                await asyncio.sleep(3.5)
            else:
                logger.warning(f"Flush failed for queued report {r.item_hash}. Will retry next flush.")
        
        db.commit()
    
    logger.info(f"Flush complete. Delivered {flushed} queued reports.")
    return {"flushed": flushed}
