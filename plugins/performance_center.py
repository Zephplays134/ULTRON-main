"""ULTRON Performance Center: fast, read-only bottleneck analysis."""

PLUGIN = {
    "name": "performance_center",
    "description": (
        "Analyze current CPU, memory, disk, GPU, and temperature telemetry. "
        "Identify the strongest measurable performance pressure and provide "
        "prioritized, safe recommendations. Read-only: never kill processes, "
        "delete files, change settings, or run system commands."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {},
        "required": [],
    },
    "tier": "core",
    "brief": "Fast read-only performance bottleneck analysis.",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        from actions.system_monitor import get_system_status
        from core.performance_engine import analyze_performance, format_performance_report

        snapshot = get_system_status()
        report = format_performance_report(analyze_performance(snapshot))
        if player is not None:
            try:
                player.show_content("PERFORMANCE CENTER", report)
            except Exception:
                pass
            try:
                player.write_log("SYS: Performance analysis completed (read-only).")
            except Exception:
                pass
        return report
    except Exception as exc:
        return f"Performance analysis is unavailable: {type(exc).__name__}: {exc}"
