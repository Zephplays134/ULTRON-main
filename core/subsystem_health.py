"""Read-only readiness checks for ULTRON's major subsystems.

No credentials, conversation contents, process names, or personal files are
returned. Checks inspect module availability, the app's own memory-store
integrity, and platform capability declarations; they do not repair anything.
"""
from __future__ import annotations

import importlib.util
import json
import platform
from pathlib import Path


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ModuleNotFoundError, ValueError, AttributeError):
        return False


def _memory_store_status() -> tuple[str, str]:
    path = Path(__file__).resolve().parents[1] / "memory" / "long_term.json"
    if not path.exists():
        return "INFO", "No saved memory file exists yet; a new store can be created when needed."
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return "WARN", "The saved memory file is not a JSON object. No changes were made."
        return "OK", "Saved memory file is readable JSON. Its contents were not displayed."
    except (OSError, UnicodeError, json.JSONDecodeError):
        return "WARN", "The saved memory file could not be read as valid JSON. No changes were made."


def _platform_status() -> tuple[str, str]:
    try:
        from core.platform_support import detect, describe_for_model
        support = detect()
        notes = describe_for_model(support)
        if support.fully_capable:
            return "OK", f"{support.os_name}: screen, input, and window-control capabilities are reported available."
        detail = f"{support.os_name}: some desktop-control capabilities are restricted."
        if notes:
            detail += " " + " ".join(str(note) for note in notes[:2])
        return "INFO", detail
    except Exception:
        return "UNAVAILABLE", "Platform capability detection is unavailable."


def collect_subsystem_health() -> dict:
    """Return readiness summaries for AI, voice, memory, automation, OS, recovery and HUD."""
    checks = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"name": name, "status": status, "detail": detail})

    ai_core = all(_module_available(m) for m in (
        "core.tasks.brain", "core.gemini", "providers.registry"
    ))
    ai_sdk = _module_available("google.genai")
    if ai_core and ai_sdk:
        add("AI brain", "OK", "Tool-calling engine and Gemini SDK are discoverable. Provider credentials were not inspected.")
    elif ai_core:
        add("AI brain", "CHECK", "Core reasoning modules are present; Gemini SDK is unavailable. Other configured providers may still work.")
    else:
        add("AI brain", "WARN", "One or more core reasoning modules are unavailable.")

    voice_core = all(_module_available(m) for m in ("core.stt", "core.tts"))
    audio = _module_available("sounddevice")
    numeric = _module_available("numpy")
    if voice_core and audio and numeric:
        add("Voice system", "OK", "Speech recognition/synthesis modules and audio dependencies are discoverable.")
    elif voice_core:
        add("Voice system", "CHECK", "Voice modules exist, but one or more audio dependencies are unavailable.")
    else:
        add("Voice system", "WARN", "A speech recognition or synthesis module is unavailable.")

    memory_status, memory_detail = _memory_store_status()
    add("Memory system", memory_status, memory_detail)

    automation_modules = ("core.tasks.engine", "core.action_loader", "core.confirm", "core.undo")
    if all(_module_available(m) for m in automation_modules):
        add("Automation", "OK", "Task scheduler, action loader, confirmation gate, and undo stack are present.")
    else:
        add("Automation", "WARN", "One or more task or action-safety modules are unavailable.")

    os_status, os_detail = _platform_status()
    add("Windows / desktop integration", os_status, os_detail)

    recovery_modules = ("core.confirm", "core.undo", "core.outcome", "core.code_checks")
    if all(_module_available(m) for m in recovery_modules):
        add("Error recovery", "OK", "Confirmation, undo, outcome reporting, and code-check modules are present.")
    else:
        add("Error recovery", "WARN", "One or more recovery or validation modules are unavailable.")

    hud_ready = all(_module_available(m) for m in ("PyQt6.QtWidgets", "gui.hud", "gui.metrics"))
    add("Desktop dashboard", "OK" if hud_ready else "WARN",
        "Qt HUD and telemetry modules are discoverable." if hud_ready
        else "The Qt HUD or telemetry dependency is unavailable.")

    attention = sum(1 for item in checks if item["status"] in ("WARN", "CHECK"))
    unavailable = sum(1 for item in checks if item["status"] == "UNAVAILABLE")
    overall = "ATTENTION" if attention else ("PARTIAL" if unavailable else "READY")
    return {
        "overall": overall,
        "attention_count": attention,
        "unavailable_count": unavailable,
        "checks": checks,
    }


def format_subsystem_health(report: dict) -> str:
    lines = [
        "ULTRON SUBSYSTEM READINESS",
        f"Overall status: {report.get('overall', 'UNKNOWN')}",
    ]
    for item in report.get("checks", []):
        lines.append(f"[{item['status']}] {item['name']}: {item['detail']}")
    lines.append(
        "Privacy and safety: readiness checks only. API keys, memory contents, "
        "conversation text, and personal file contents are not displayed."
    )
    return "\n".join(lines)
