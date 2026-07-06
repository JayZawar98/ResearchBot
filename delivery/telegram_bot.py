import asyncio
import httpx
import logging
from config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"

def format_report(report: dict) -> str:
    """
    Format the opportunity report nicely using Markdown.
    Includes clear sections for both gaps and trends.
    """
    
    # Determine the type emoji
    signal_type = report.get("signal_type", "gap").lower()
    type_emoji = "🚨" if signal_type == "gap" else "📈"
    type_label = "UNDERSERVED GAP" if signal_type == "gap" else "EMERGING TREND"
    
    score = report.get("confidence_score", 0)
    score_emoji = "🔥" if score >= 85 else "✅"

    # Format the message
    msg = f"*{type_emoji} NEW {type_label} IDENTIFIED {score_emoji}*\n\n"
    
    msg += f"**Domain:** {report.get('domain', 'Unknown')}\n"
    msg += f"**Confidence Score:** {score}/100\n\n"
    
    msg += f"**🔍 The Issue / Opportunity:**\n{report.get('issue_identified', 'N/A')}\n\n"
    msg += f"**📊 Justification:**\n{report.get('justification', 'N/A')}\n\n"
    msg += f"**💡 Proposed Solution:**\n{report.get('proposed_solution', 'N/A')}\n\n"
    
    msg += f"**⚔️ Existing Alternatives:**\n{report.get('existing_alternatives', 'None')}\n\n"
    msg += f"**✨ Differentiation:**\n{report.get('differentiation', 'N/A')}\n\n"
    
    msg += f"**⚙️ Requirements:**\n{report.get('requirements', 'N/A')}\n\n"
    msg += f"**🚀 Scalability:**\n{report.get('scalability', 'N/A')}\n\n"
    
    # Format references
    refs = report.get('references', [])
    if refs:
        msg += "**🔗 References:**\n"
        for i, ref in enumerate(refs, 1):
            msg += f"{i}. {ref}\n"
            
    return msg

async def _send_message(chat_id: str, text: str, disable_preview: bool = True):
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        logger.warning(f"Telegram credentials missing. Attempted to send to {chat_id}")
        return False
        
    url = TELEGRAM_API.format(token=settings.TELEGRAM_BOT_TOKEN)
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": disable_preview
    }
    
    # Retry up to 3 times with exponential backoff on 429
    for attempt in range(3):
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, timeout=10.0)
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 5 * (attempt + 1)))
                    logger.warning(f"Telegram 429: retrying after {retry_after}s (attempt {attempt+1}/3)")
                    await asyncio.sleep(retry_after)
                    continue
                response.raise_for_status()
                return True
            except httpx.HTTPStatusError as e:
                logger.error(f"Telegram HTTP error: {e}")
                return False
            except Exception as e:
                logger.error(f"Failed to send Telegram message: {e}")
                return False
    
    logger.error("Telegram: all 3 retry attempts failed.")
    return False

async def send_report(report: dict):
    """Send an opportunity report to the main report group."""
    text = format_report(report)
    return await _send_message(settings.TELEGRAM_REPORT_CHAT_ID, text)

async def send_health_alert(text: str):
    """Send health summaries and alerts to the private alert chat."""
    alert_text = f"🤖 **Agent Health Alert**\n\n{text}"
    return await _send_message(settings.TELEGRAM_ALERT_CHAT_ID, alert_text)

async def send_error_alert(error_text: str):
    """Send error details to the private alert chat."""
    alert_text = f"❌ **Agent Error**\n\n```\n{error_text}\n```"
    return await _send_message(settings.TELEGRAM_ALERT_CHAT_ID, alert_text)
