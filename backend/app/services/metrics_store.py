from collections import deque
from time import time

# store last 300 points (~10 minutes if you push every 2s)
_METRICS = deque(maxlen=300)

def add_point(system: dict, gpu: dict):
    _METRICS.append({
        "ts": int(time()),
        "cpu": system.get("cpu_percent", 0),
        "ram": system.get("ram_percent", 0),
        "gpu": (gpu.get("gpu_util_percent", 0) if gpu.get("available") else 0),
    })

def get_points(limit: int = 120):
    pts = list(_METRICS)
    return pts[-limit:]
