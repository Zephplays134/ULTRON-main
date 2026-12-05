"""Read-only view of ULTRON's pending confirmation and undo state.

This plugin never confirms, cancels, executes, or reverses an action. It only
summarizes the state already held by core.confirm and core.undo.
"""

PLUGIN = {
    "name": "automation_safety_status",
    "description": (
        "Show ULTRON's current automation safety state: whether an action is "
        "waiting for the user's explicit HUD confirmation and which recent "
        "reversible actions are available to undo. Read-only: never execute, "
        "confirm, cancel, or undo an action."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {},
        "required": [],
    },
    "tier": "core",
    "brief": "Read-only pending-confirmation and undo status.",
}


def build_report() -> str:
    """Return safe, concise state from the confirmation gate and undo stack."""
    from core.confirm import pending_title
    from core.undo import history

    pending = pending_title()
    recent = history()
    lines = ["ULTRON AUTOMATION SAFETY STATUS"]
    if pending:
        lines.append(f"Waiting for user confirmation: {pending}")
        lines.append("No action is performed until the user confirms on the HUD.")
    else:
        lines.append("No action is currently waiting for confirmation.")

    if recent:
        lines.append("Recent reversible actions (newest first):")
        lines.extend(f"{index}. {label}" for index, label in enumerate(recent[:5], 1))
        if len(recent) > 5:
            lines.append(f"{len(recent) - 5} older undo entries are also stored.")
    else:
        lines.append("No reversible actions are currently available to undo.")

    lines.append("Safety: this report did not execute, confirm, cancel, or undo anything.")
    return "\n".join(lines)


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        report = build_report()
        if player is not None:
            try:
                player.show_content("AUTOMATION SAFETY", report)
            except Exception:
                pass
            try:
                player.write_log("SYS: Automation safety status inspected (read-only).")
            except Exception:
                pass
        return "ULTRON's automation safety status is displayed. No action was executed or changed."
    except Exception as exc:
        return f"Automation safety status is unavailable: {type(exc).__name__}: {exc}"
