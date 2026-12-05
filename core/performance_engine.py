"""Fast, dependency-light performance analysis for ULTRON.

Consumes an already-collected telemetry snapshot and returns explainable,
conservative recommendations. It never changes system settings or processes.
"""
from __future__ import annotations


def _number(snapshot: dict, key: str) -> float | None:
    value = snapshot.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if 0.0 <= value <= 100.0 else None


def analyze_performance(snapshot: dict) -> dict:
    """Classify the strongest measurable pressure and suggest safe next steps."""
    if not isinstance(snapshot, dict):
        raise TypeError("snapshot must be a dictionary")

    metrics = {
        "CPU": _number(snapshot, "cpu_percent"),
        "Memory": _number(snapshot, "ram_percent"),
        "System drive": _number(snapshot, "disk_percent"),
        "GPU": _number(snapshot, "gpu_percent"),
    }
    temperature = snapshot.get("cpu_temp_c")
    if isinstance(temperature, (int, float)) and not isinstance(temperature, bool):
        if 0 < float(temperature) < 150:
            metrics["CPU temperature"] = float(temperature)

    pressure = []
    for name, value in metrics.items():
        if value is None or name == "GPU":
            continue
        # Temperature is translated into a comparable pressure scale.
        if name == "CPU temperature":
            level = min(100.0, max(0.0, (value - 45.0) * 2.0))
        else:
            level = value
        pressure.append((level, name, value))

    if not pressure:
        overall = "LIMITED DATA"
        primary = None
        recommendations = [
            "System telemetry is unavailable. Check that psutil is installed and that the operating system exposes performance counters."
        ]
        pressure_index = None
    else:
        pressure.sort(reverse=True)
        pressure_index, strongest, _ = pressure[0]
        critical = any(
            (name in ("CPU", "Memory") and value >= 95)
            or (name == "System drive" and value >= 99)
            or (name == "CPU temperature" and value >= 95)
            for _, name, value in pressure
        )
        overall = "CRITICAL" if critical else (
            "HIGH LOAD" if pressure_index >= 85
            else ("MODERATE LOAD" if pressure_index >= 65 else "NORMAL")
        )
        primary = strongest if pressure_index >= 65 else None

        recommendations = []
        for level, name, _ in pressure:
            if level < 75:
                continue
            if name == "CPU":
                recommendations.append("CPU is busy: close only apps you recognize and are not using; avoid ending unknown background processes.")
            elif name == "Memory":
                recommendations.append("Memory is under pressure: save your work, then close unused apps or browser tabs.")
            elif name == "System drive":
                recommendations.append("System drive is nearly full: review large files and temporary files yourself; ULTRON will not delete anything.")
            elif name == "CPU temperature":
                recommendations.append("Temperature is elevated: improve airflow, keep vents clear, and reduce demanding workloads if needed.")
        if not recommendations:
            recommendations.append("No major pressure threshold is currently crossed. Keep monitoring; no optimization action is needed.")

    available = sum(value is not None for value in metrics.values())
    return {
        "overall": overall,
        "primary_bottleneck": primary,
        "pressure_index": round(pressure_index, 1) if pressure_index is not None else None,
        "available_metrics": available,
        "metrics": metrics,
        "recommendations": recommendations,
        "safety": "Analysis only: no processes were stopped, files deleted, settings changed, or commands executed.",
    }


def format_performance_report(report: dict) -> str:
    """Format a concise HUD-ready report."""
    primary = report.get("primary_bottleneck")
    if primary:
        source = primary
    elif report.get("overall") == "LIMITED DATA":
        source = "Not enough telemetry"
    else:
        source = "No significant bottleneck"
    lines = [
        "ULTRON PERFORMANCE CENTER",
        f"Status: {report.get('overall', 'UNKNOWN')}",
        f"Primary pressure source: {source}",
    ]
    pressure = report.get("pressure_index")
    lines.append(f"Pressure index: {pressure}/100" if pressure is not None else "Pressure index: unavailable")
    lines.append("Telemetry:")
    for name, value in report.get("metrics", {}).items():
        if value is None:
            rendered = "unavailable"
        elif name == "CPU temperature":
            rendered = f"{value:.1f} °C"
        else:
            rendered = f"{value:.1f}%"
        lines.append(f"- {name}: {rendered}")
    lines.append("Recommended next steps:")
    lines.extend(f"- {item}" for item in report.get("recommendations", []))
    lines.append(report.get("safety", "Analysis only; no system changes were made."))
    return "\n".join(lines)
