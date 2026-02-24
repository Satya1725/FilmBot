import psutil
import time

try:
    import pynvml  # optional
    _HAS_NVML = True
except Exception:
    _HAS_NVML = False

def get_cpu_ram_disk():
    cpu = psutil.cpu_percent(interval=0.2)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu_percent": cpu,
        "ram_percent": ram.percent,
        "ram_used_gb": round(ram.used / (1024**3), 2),
        "ram_total_gb": round(ram.total / (1024**3), 2),
        "disk_percent": disk.percent,
    }

def get_gpu():
    # NVIDIA only (optional)
    if not _HAS_NVML:
        return {"available": False, "reason": "pynvml not installed or GPU not available"}

    try:
        pynvml.nvmlInit()
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        util = pynvml.nvmlDeviceGetUtilizationRates(handle)
        mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
        temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)

        return {
            "available": True,
            "gpu_util_percent": util.gpu,
            "gpu_mem_util_percent": util.memory,
            "vram_used_mb": round(mem.used / (1024**2), 0),
            "vram_total_mb": round(mem.total / (1024**2), 0),
            "temp_c": temp,
        }
    except Exception as e:
        return {"available": False, "reason": str(e)}

def get_system_metrics():
    metrics = get_cpu_ram_disk()
    gpu_metrics = get_gpu()
    metrics["gpu"] = gpu_metrics
    return metrics