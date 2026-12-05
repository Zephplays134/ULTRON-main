"""Read-only system diagnostics surfaced inside the ULTRON HUD."""

from core.system_diagnostics import collect_diagnostics, format_report

PLUGIN = {
    "name": "system_diagnostics",
    "description": (
        "Run a read-only health check of this computer and the ULTRON Python "
        "environment. Use when the user asks to diagnose ULTRON, check system "
        "health, inspect Windows readiness, or produce a system diagnostics report. "
        "This tool does not repair, optimize, delete, install, or change anything."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {},
        "required": [],
    },
    "tier": "core",
    "brief": "Read-only computer and ULTRON environment health report.",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        report = collect_diagnostics()
        rendered = format_report(report)
        if player is not None:
            try:
                player.show_content("SYSTEM DIAGNOSTICS", rendered)
            except Exception:
                pass
            try:
                player.write_log(
                    f"SYS: Diagnostics completed — {report['overall']} "
                    f"({report['attention_count']} item(s) need attention)."
                )
            except Exception:
                pass

        if report["overall"] == "HEALTHY":
            return "The read-only system diagnostics completed. No attention warnings were detected."
        return (
            f"The read-only diagnostics completed with status {report['overall']}. "
            f"{report['attention_count']} item(s) need attention and "
            f"{report['unavailable_count']} reading(s) were unavailable. "
            "The detailed report is displayed in the ULTRON panel."
        )
    except Exception as exc:
        return f"System diagnostics could not complete: {type(exc).__name__}: {exc}"
