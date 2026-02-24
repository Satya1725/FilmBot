import asyncio
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from scripts.ingest_tmdb import ingest_year

router = APIRouter()

# ---- In-memory job state (simple) ----
_job_lock = asyncio.Lock()
_job_status = {
    "running": False,
    "year": None,
    "message": "idle",
}


class IngestRequest(BaseModel):
    year: int = Field(..., ge=1900, le=2100)


@router.get("/ingest/status")
async def ingest_status():
    return _job_status


@router.post("/ingest")
async def ingest(req: IngestRequest):
    """
    Trigger TMDb ingestion for a year.
    Body: { "year": 2019 }
    Runs in background and prevents parallel ingestion.
    """
    year = req.year

    # Prevent parallel ingestion
    if _job_status["running"]:
        raise HTTPException(
            status_code=409,
            detail=f"Ingestion already running for year={_job_status['year']}. Check /api/ingest/status",
        )

    async def run_job():
        async with _job_lock:
            _job_status["running"] = True
            _job_status["year"] = year
            _job_status["message"] = "running"

            try:
                # You can adjust max_pages / concurrency defaults here
                await ingest_year(year, max_pages=None, concurrency=6)
                _job_status["message"] = "completed"
            except Exception as e:
                _job_status["message"] = f"failed: {type(e).__name__}: {e}"
            finally:
                _job_status["running"] = False

    # Fire-and-forget background task
    asyncio.create_task(run_job())

    return {
        "ok": True,
        "message": f"Started ingestion for year={year}. Track progress at /api/ingest/status",
        "status_url": f" Status {_job_status}",
    }