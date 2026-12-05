"""
actions/briefing.py — Briefing mode, the seventh AI mode.

MarkVII 100 R3. One pass over what matters right now, compiled from what is
already in the tree: weather (wttr.in — free, keyless, plain text), the
machine's own status (actions/system_monitor.py) and the routines engine's
schedule (core/routines). The division of labor is the same one the other
R2/R3 tools follow: the tool compiles, the assistant narrates. No model call
lives here.
"""

from __future__ import annotations

import urllib.parse
import urllib.request


def _weather(city: str) -> str:
    """One line from wttr.in: no key, no account, plain text."""
    url = "https://wttr.in/" + urllib.parse.quote(city, safe="") + "?format=3"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            line = resp.read().decode("utf-8", "replace").strip()
        return line if line else f"No weather came back for {city}."
    except Exception as e:
        return f"Weather unavailable ({type(e).__name__})."


def _system() -> str:
    try:
        from actions.system_monitor import get_system_status
        st = get_system_status()
        bits = [
            f"CPU {st['cpu_percent']}%",
            f"RAM {st['ram_percent']}% ({st['ram_used_gb']} of {st['ram_total_gb']} GB)",
        ]
        if st.get("cpu_temp_c"):
            bits.append(f"CPU temp {st['cpu_temp_c']}C")
        if st.get("gpu_percent") is not None and st["gpu_percent"] >= 0:
            bits.append(f"GPU {st['gpu_percent']}%")
        bits.append(f"up {st['uptime']}")
        return ", ".join(bits)
    except Exception as e:
        return f"System status unavailable ({type(e).__name__})."


def _routines() -> str | None:
    """The routines schedule, or None when routines are not running."""
    try:
        from core.routines import desktop
        eng = desktop.engine()
        if eng is None:
            return None
        rows = eng.list()
        if not rows:
            return "No routines on the schedule."
        out = []
        for r in rows:
            try:
                when = eng.describe(r)
            except Exception:
                when = ""
            name = r.get("name") or r.get("text") or str(r.get("id", "?"))
            out.append(f"• {name}" + (f" — {when}" if when else ""))
        return "\n".join(out)
    except Exception:
        return None


def _news(headlines: int) -> str | None:
    """BRIEFING+ levels pull headlines through the web_search tool's news
    mode, one headline per bought level. No level, no news section."""
    if headlines <= 0:
        return None
    try:
        from actions.web_search import web_search
        raw = web_search({"query": "top news headlines today", "mode": "news"})
        lines = [ln.strip().lstrip("-• ") for ln in raw.splitlines() if ln.strip()]
        return "\n".join(f"• {ln}" for ln in lines[:headlines]) or None
    except Exception:
        return None


def briefing(parameters=None, player=None, session_memory=None) -> str:
    params = dict(parameters or {})
    city = str(params.get("city") or "").strip()

    sections: list[str] = []
    if city:
        sections.append(f"Weather — {_weather(city)}")
    else:
        sections.append("Weather — no city given; ask the user for one or pass city=...")

    sections.append(f"System — {_system()}")

    routines_block = _routines()
    if routines_block:
        sections.append(f"Routines —\n{routines_block}")

    try:
        from actions.upgrades import level as upgrade_level
        news = _news(upgrade_level("briefing"))
        if news:
            sections.append(f"News —\n{news}")
    except Exception:
        pass

    return (
        "Briefing compiled. Narrate it in your own voice — lead with anything "
        "that needs action:\n\n" + "\n\n".join(sections)
    )


# ── Tool declaration (auto-discovered by core/action_loader.py) ──────────────
TOOL = {
    "name": "briefing",
    "description": (
        "Briefing mode's compiler. Gathers one pass over what matters right "
        "now: weather (wttr.in, free and keyless — pass 'city', e.g. Ithaca), "
        "the machine's own status, and the routines schedule. It returns the "
        "compiled block; YOU narrate it in your own reply, leading with "
        "anything that needs action. No city means the weather line asks for "
        "one — say so, do not skip it silently."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "city": {
                "type": "STRING",
                "description": "the city for the weather line, e.g. Ithaca",
            },
        },
        "required": [],
    },
    "handler": briefing,
    "tier": "core",
}
