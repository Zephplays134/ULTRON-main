"""Read-only diagnostics for ULTRON desktop installations.

This module reports coarse system health without changing OS settings, opening
network connections, enumerating personal files, or exposing process names.
Every probe is isolated so unsupported hardware cannot prevent a report.
"""
from __future__ import annotations

import importlib.util
import platform
import sys
from datetime import datetime
from pathlib import Path

import psutil


_CORE_MODULES = (
    ("PyQt6", "Desktop interface"),
    ("numpy", "Numerical/audio support"),
    ("sounddevice", "Microphone and audio I/O"),
    ("google.genai", "Gemini provider"),
)


def _safe_probe(fn, fallback=None):
    try:
        return fn()
    except Exception:
        return fallback


def collect_diagnostics() -> dict:
    """Collect a privacy-conscious, read-only snapshot of local system health."""
    checks: list[dict] = []

    def add(status: str, label: str, detail: str) -> None:
        checks.append({"status": status, "label": label, "detail": detail})

    os_name = platform.system()
    os_version = platform.version() if os_name == "Windows" else platform.release()
    add("INFO", "Operating system", f"{os_name} {os_version}")
    add("INFO", "Python runtime",
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} "
        f"({platform.architecture()[0]})")

    cpu_count = _safe_probe(lambda: psutil.cpu_count(logical=True), None)
    cpu_percent = _safe_probe(lambda: psutil.cpu_percent(interval=None), None)
    if cpu_count:
        detail = f"{cpu_count} logical processors"
        if cpu_percent is not None:
            detail += f"; current load {cpu_percent:.0f}%"
        add("OK", "Processor", detail)
    else:
        add("UNAVAILABLE", "Processor", "Processor telemetry is unavailable.")

    memory = _safe_probe(psutil.virtual_memory, None)
    if memory is not None:
        status = "WARN" if memory.percent >= 90 else "OK"
        add(status, "Memory",
            f"{memory.percent:.0f}% used; {memory.available / 1024**3:.1f} GB available "
            f"of {memory.total / 1024**3:.1f} GB")
    else:
        add("UNAVAILABLE", "Memory", "Memory telemetry is unavailable.")

    drive = Path.home().anchor or "/"
    disk = _safe_probe(lambda: psutil.disk_usage(drive), None)
    if disk is not None:
        status = "WARN" if disk.percent >= 95 else ("CHECK" if disk.percent >= 90 else "OK")
        add(status, "System storage",
            f"{disk.percent:.0f}% used; {disk.free / 1024**3:.1f} GB free "
            f"of {disk.total / 1024**3:.1f} GB. No files were changed.")
    else:
        add("UNAVAILABLE", "System storage", "Storage telemetry is unavailable.")

    interfaces = _safe_probe(psutil.net_if_stats, None)
    if interfaces is not None:
        active = sum(1 for item in interfaces.values() if item.isup)
        if active:
            add("OK", "Network adapters",
                f"{active} active adapter(s) detected. Internet access was not tested.")
        else:
            add("CHECK", "Network adapters",
                "No active network adapter was detected. Internet access was not tested.")
    else:
        add("UNAVAILABLE", "Network adapters", "Adapter status is unavailable.")

    battery = _safe_probe(psutil.sensors_battery, None)
    if battery is None:
        add("INFO", "Battery", "No battery telemetry available (common on desktop PCs).")
    else:
        status = "WARN" if battery.percent <= 15 and not battery.power_plugged else "OK"
        power = "plugged in" if battery.power_plugged else "on battery"
        add(status, "Battery", f"{battery.percent:.0f}% remaining; {power}.")

    boot_time = _safe_probe(psutil.boot_time, None)
    if boot_time is not None:
        import time
        uptime = max(0, int(time.time() - boot_time))
        hours, remainder = divmod(uptime, 3600)
        days, hours = divmod(hours, 24)
        add("OK", "System uptime", f"{days}d {hours}h {remainder // 60}m")

    for module, purpose in _CORE_MODULES:
        available = _safe_probe(lambda name=module: importlib.util.find_spec(name) is not None, False)
        add("OK" if available else "WARN", f"Dependency: {module}",
            f"{purpose} is available." if available else
            f"{purpose} package is not discoverable in this Python environment.")

    # Include the major application subsystems in the same HUD report.
    from core.subsystem_health import collect_subsystem_health

    subsystem_report = collect_subsystem_health()
    for item in subsystem_report["checks"]:
        checks.append({
            "status": item["status"],
            "label": f"Subsystem: {item['name']}",
            "detail": item["detail"],
        })

    attention = sum(1 for item in checks if item["status"] in ("WARN", "CHECK"))
    unavailable = sum(1 for item in checks if item["status"] == "UNAVAILABLE")
    overall = "ATTENTION" if attention else ("PARTIAL" if unavailable else "HEALTHY")

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "os": os_name,
        "overall": overall,
        "attention_count": attention,
        "unavailable_count": unavailable,
        "checks": checks,
    }


def format_report(report: dict) -> str:
    """Render a compact report suitable for the HUD and activity panel."""
    lines = [
        "ULTRON SYSTEM DIAGNOSTICS",
        f"Overall status: {report.get('overall', 'UNKNOWN')}",
        f"Generated: {report.get('generated_at', 'unknown')}",
        "",
    ]
    for item in report.get("checks", []):
        lines.append(f"[{item['status']}] {item['label']}: {item['detail']}")
    lines.extend([
        "",
        "Safety: read-only checks only. No settings, files, processes, or network "
        "connections were changed. Adapter status does not prove internet access.",
    ])
    return "\n".join(lines)
