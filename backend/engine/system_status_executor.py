from pydantic import BaseModel, Field
import psutil

from schemas.command import SystemStatusPayload


def system_status_executor() -> SystemStatusPayload:
    cpu_percent = psutil.cpu_percent(interval=1)
    virtual_memory = psutil.virtual_memory()
    ram_used_bytes = virtual_memory.used
    ram_total_bytes = virtual_memory.total
    
    battery = psutil.sensors_battery()
    
    if battery:
        battery_percent = battery.percent
    else:
        battery_percent = None
    
    return {
        "cpu_percent": cpu_percent,
        "ram_used_bytes": ram_used_bytes,
        "ram_total_bytes": ram_total_bytes,
        "battery_percent": battery_percent
    }