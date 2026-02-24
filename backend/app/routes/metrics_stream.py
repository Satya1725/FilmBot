import json
import time
from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from app.services.metrics_service import get_cpu_ram_disk, get_gpu

router = APIRouter()

@router.get("/metrics/stream")
def metrics_stream():
    def event_generator():
        while True:
            payload = {
                "system": get_cpu_ram_disk(),
                "gpu": get_gpu(),
                "model": {
                    "model_name": "demo-film-bot",
                    # later you can wire real counters:
                    "requests_total": 0,
                    "avg_latency_ms": 0,
                },
                "ts": time.time(),
            }

            # SSE expects strings
            yield {
                "event": "metrics",
                "data": json.dumps(payload),
            }

            # push every 2 seconds (change if you want)
            time.sleep(2)

    return EventSourceResponse(event_generator())
