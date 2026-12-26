
"""Collect system metrics for the CyberPulse Device Agent."""

import platform
import socket
from datetime import datetime, timezone
from typing import Any

import psutil


def collect_metrics() -> dict[str, Any]:
    """Collect CPU, memory, disk, network and system information."""

    cpu_percent = psutil.cpu_percent(interval=1)

    memory = psutil.virtual_memory()

    disk = psutil.disk_usage("/" if platform.system() != "Windows" else "C:\\")

    network = psutil.net_io_counters()

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cpu": {
            "usage_percent": cpu_percent,
            "logical_cores": psutil.cpu_count(logical=True),
        },
        "memory": {
            "total_bytes": memory.total,
            "available_bytes": memory.available,
            "used_bytes": memory.used,
            "usage_percent": memory.percent,
        },
        "disk": {
            "total_bytes": disk.total,
            "used_bytes": disk.used,
            "free_bytes": disk.free,
            "usage_percent": disk.percent,
        },
        "network": {
            "bytes_sent": network.bytes_sent,
            "bytes_received": network.bytes_recv,
        },
        "system": {
            "hostname": socket.gethostname(),
            "operating_system": platform.system(),
            "os_release": platform.release(),
            "architecture": platform.machine(),
            "processor": platform.processor(),
        },
    }
