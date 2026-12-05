"""
System Monitor — background metric checks with voice alert support.
Read-only telemetry; no subprocess calls on any platform.
"""
import ctypes
from pathlib import Path
import platform
import time

import psutil

_OS = platform.system()  # "Windows" | "Darwin" | "Linux"

DEFAULT_THRESHOLDS = {
    "cpu": 90.0,
    "ram": 90.0,
    "temp": 85.0,
    "gpu": 95.0,
    "disk": 95.0,
}

_COOLDOWN = 300
_CPU_STREAK = 3

# ── NVML DLL cache (Windows: nvml.dll, Linux: libnvidia-ml.so.1) ─────────────
_nvml_lib: object = None
_nvml_ok: object = None  # None=untested  True=works  False=unavailable


def _nvml_gpu() -> float:
    """GPU utilisation via NVML — zero subprocess on all platforms."""
    global _nvml_lib, _nvml_ok
    if _nvml_ok is False:
        return -1.0
    try:
        class _Util(ctypes.Structure):
            _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]

        if _nvml_lib is None:
            if _OS == "Windows":
                candidates = ("nvml", r"C:\Windows\System32\nvml.dll")
                loader = ctypes.WinDLL
            else:
                candidates = (
                    "libnvidia-ml.so.1",
                    "libnvidia-ml.so",
                    "libnvidia-ml.dylib",
                )
                loader = ctypes.CDLL
            for name in candidates:
                try:
                    lib = loader(name)
                    lib.nvmlInit_v2()
                    _nvml_lib = lib
                    break
                except Exception:
                    continue

        if _nvml_lib is None:
            _nvml_ok = False
            return -1.0

        dev = ctypes.c_void_p()
        _nvml_lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(dev))
        usage = _Util()
        _nvml_lib.nvmlDeviceGetUtilizationRates(dev, ctypes.byref(usage))
        _nvml_ok = True
        return float(usage.gpu)
    except Exception:
        _nvml_ok = False
        return -1.0


def _get_gpu_usage() -> float:
    """Return GPU utilization, or -1 when no supported GPU telemetry exists."""
    try:
        import pynvml  # type: ignore
        pynvml.nvmlInit()
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        return float(pynvml.nvmlDeviceGetUtilizationRates(handle).gpu)
    except Exception:
        return _nvml_gpu()


def _get_cpu_temp() -> float:
    """Return CPU temperature in Celsius, or -1 when unavailable."""
    try:
        temps = psutil.sensors_temperatures()
        for name in ("coretemp", "k10temp", "cpu_thermal", "acpitz",
                     "cpu-thermal", "zenpower", "it8688"):
            if name in temps and temps[name]:
                return temps[name][0].current
        for entries in temps.values():
            if entries:
                return entries[0].current
    except Exception:
        pass

    if _OS == "Windows":
        try:
            import wmi  # type: ignore
            w = wmi.WMI(namespace="root/wmi")
            zones = w.MSAcpi_ThermalZoneTemperature()
            if zones:
                return (zones[0].CurrentTemperature / 10.0) - 273.15
        except Exception:
            pass

    return -1.0


def _disk_snapshot() -> dict:
    """Read usage for the system drive; unavailable values are reported as None."""
    try:
        anchor = Path.home().anchor or "/"
        usage = psutil.disk_usage(anchor)
        return {
            "disk_percent": round(usage.percent, 1),
            "disk_used_gb": round(usage.used / 1024 ** 3, 1),
            "disk_total_gb": round(usage.total / 1024 ** 3, 1),
        }
    except Exception:
        return {"disk_percent": None, "disk_used_gb": None, "disk_total_gb": None}


def _network_snapshot() -> dict:
    """Cumulative network traffic counters since boot, not live throughput."""
    try:
        counters = psutil.net_io_counters()
        if counters is None:
            raise RuntimeError("network counters unavailable")
        return {
            "network_sent_mb": round(counters.bytes_sent / 1024 ** 2, 1),
            "network_received_mb": round(counters.bytes_recv / 1024 ** 2, 1),
        }
    except Exception:
        return {"network_sent_mb": None, "network_received_mb": None}


def _battery_snapshot() -> dict:
    """Laptop battery state; desktop PCs and unsupported drivers return None."""
    try:
        battery = psutil.sensors_battery()
        if battery is None:
            raise RuntimeError("battery telemetry unavailable")
        seconds = battery.secsleft
        return {
            "battery_percent": round(float(battery.percent), 1),
            "battery_plugged": bool(battery.power_plugged),
            "battery_seconds_left": int(seconds) if seconds is not None and seconds >= 0 else None,
        }
    except Exception:
        return {
            "battery_percent": None,
            "battery_plugged": None,
            "battery_seconds_left": None,
        }


def get_system_status() -> dict:
    """Read-only snapshot of CPU, memory, disk, network, battery and uptime."""
    cpu = psutil.cpu_percent(interval=0.2)
    ram = psutil.virtual_memory()
    temp = _get_cpu_temp()
    gpu = _get_gpu_usage()

    uptime_secs = max(0.0, time.time() - psutil.boot_time())
    uptime_h = int(uptime_secs // 3600)
    uptime_m = int((uptime_secs % 3600) // 60)

    return {
        "cpu_percent": round(cpu, 1),
        "ram_percent": round(ram.percent, 1),
        "ram_used_gb": round(ram.used / 1024 ** 3, 1),
        "ram_total_gb": round(ram.total / 1024 ** 3, 1),
        "cpu_temp_c": round(temp, 1) if temp > 0 else None,
        "gpu_percent": round(gpu, 1) if gpu >= 0 else None,
        **_disk_snapshot(),
        **_network_snapshot(),
        **_battery_snapshot(),
        "uptime": f"{uptime_h}h {uptime_m}m",
        "process_count": len(psutil.pids()),
    }


class SystemMonitor:
    """Stateful monitor with alert cooldowns; call check() periodically."""

    def __init__(self, thresholds: dict | None = None):
        self.thresholds = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
        self._last_alert: dict[str, float] = {}
        self._cpu_streak = 0

    def _can_alert(self, key: str) -> bool:
        return (time.monotonic() - self._last_alert.get(key, 0)) > _COOLDOWN

    def _record(self, key: str):
        self._last_alert[key] = time.monotonic()

    def check(self) -> str | None:
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            temp = _get_cpu_temp()
            gpu = _get_gpu_usage()
        except Exception:
            return None

        alerts: list[str] = []

        if cpu >= self.thresholds["cpu"]:
            self._cpu_streak += 1
            if self._cpu_streak >= _CPU_STREAK and self._can_alert("cpu"):
                alerts.append(
                    f"[SYSTEM_ALERT] CPU usage has been critically high ({cpu:.0f}%) "
                    "for several seconds. Warn the user in their language and suggest "
                    "closing heavy applications."
                )
                self._record("cpu")
                self._cpu_streak = 0
        else:
            self._cpu_streak = 0

        if ram >= self.thresholds["ram"] and self._can_alert("ram"):
            alerts.append(
                f"[SYSTEM_ALERT] RAM is at {ram:.0f}% — nearly exhausted. "
                "Warn the user in their language and suggest freeing memory."
            )
            self._record("ram")

        if temp > 0 and temp >= self.thresholds["temp"] and self._can_alert("temp"):
            alerts.append(
                f"[SYSTEM_ALERT] CPU temperature is {temp:.0f}°C — above the safe limit. "
                "Warn the user in their language and advise reducing system load "
                "or checking cooling."
            )
            self._record("temp")

        if gpu >= 0 and gpu >= self.thresholds["gpu"] and self._can_alert("gpu"):
            alerts.append(
                f"[SYSTEM_ALERT] GPU load is at {gpu:.0f}%. "
                "Briefly inform the user in their language."
            )
            self._record("gpu")

        try:
            disk = _disk_snapshot()["disk_percent"]
            if (disk is not None and disk >= self.thresholds["disk"]
                    and self._can_alert("disk")):
                alerts.append(
                    f"[SYSTEM_ALERT] System drive is {disk:.0f}% full. "
                    "Warn the user and suggest reviewing large files; do not delete anything."
                )
                self._record("disk")
        except Exception:
            pass

        return " ".join(alerts) if alerts else None
