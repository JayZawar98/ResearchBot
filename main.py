from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging

from storage.db import init_db
from scheduler.run_cycle import start_scheduler, run_cycle, flush_queued_reports, flush_queued_sync

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite DB
    logger.info("Initializing database...")
    init_db()
    
    # Start the scheduler
    start_scheduler()
    
    yield
    
    logger.info("Shutting down...")

app = FastAPI(lifespan=lifespan, title="Opportunity Agent")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/run-now")
async def run_now():
    """Manually trigger a full collection + analysis cycle."""
    logger.info("Manual cycle triggered via /run-now")
    result = await run_cycle()
    return {"triggered": True, "result": result}

@app.post("/flush-now")
async def flush_now():
    """Manually trigger the 30-min queued report flush."""
    logger.info("Manual flush triggered via /flush-now")
    result = await flush_queued_reports()
    return {"triggered": True, "result": result}
