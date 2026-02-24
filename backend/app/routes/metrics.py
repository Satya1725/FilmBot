from fastapi import APIRouter
from app.services.metrics_service import get_cpu_ram_disk, get_gpu

router = APIRouter()

@router.get("/metrics/current")
def metrics_current():
    return {
        "system": get_cpu_ram_disk(),
        "gpu": get_gpu(),
        "model": {
            "model_name": "demo-film-bot",
            "requests_total": 0,
            "avg_latency_ms": 0,
        }
    }
