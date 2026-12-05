"""
actions/upgrades.py — the upgrades system, reworked for MarkVII 100 R4.

The coins-and-upgrades loop the user knows from their other projects, rebuilt
for a desktop assistant instead of a Discord server. You earn coins for work
actually done, claim a daily bonus, and spend them on three upgrades that each
reach into the tree and change something real:

  BRIEFING+    adds top news headlines to the briefing, one per level
               (read by actions/briefing.py).
  WAKE STAMINA widens the awake window before auto-sleep, +60 s per level
               (read by main.py at startup, so a new level kicks in on the
               next start).
  COIN ENGINE  +25% coins from every earn, per level (applied instantly).

State lives in data/upgrades.json, one small JSON file, written on every
change. Nothing here is a promise: each upgrade's effect text says where it
lands and when.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

STORE = Path(__file__).resolve().parent.parent / "data" / "upgrades.json"

# The earn cap. The assistant calls earn after real work; the cap keeps a
# runaway session from minting a fortune in one go.
MAX_EARN = 50
DAILY_COINS = 25
DAILY_XP = 10

UPGRADES: dict[str, dict] = {
    "briefing": {
        "name": "BRIEFING+",
        "max": 3,
        "costs": [60, 120, 180],
        "effect": "adds top news headlines to the briefing, one per level",
    },
    "wake": {
        "name": "WAKE STAMINA",
        "max": 3,
        "costs": [40, 80, 120],
        "effect": "+60s awake window before auto-sleep, per level (kicks in on next start)",
    },
    "engine": {
        "name": "COIN ENGINE",
        "max": 3,
        "costs": [50, 100, 150],
        "effect": "+25% coins from every earn, per level (instant)",
    },
}

RANKS = (
    (0, "Cadet"),
    (100, "Operator"),
    (250, "Specialist"),
    (500, "Commander"),
    (1000, "Legend"),
)


def _load() -> dict:
    try:
        data = json.loads(STORE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {"coins": 0, "xp": 0, "last_daily": "", "levels": {}, "history": []}


def _save(state: dict) -> None:
    try:
        STORE.parent.mkdir(parents=True, exist_ok=True)
        STORE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except Exception:
        pass


def level(key: str) -> int:
    """The bought level of one upgrade, 0 when unbought. Read by other files."""
    state = _load()
    levels = state.get("levels") or {}
    try:
        return int(levels.get(key, 0))
    except Exception:
        return 0


def wake_stamina_seconds(base: float) -> float:
    """The awake window with WAKE STAMINA applied. main.py calls this once
    at startup; a level bought mid-session kicks in on the next start."""
    return float(base) + 60.0 * min(level("wake"), UPGRADES["wake"]["max"])


def _rank(xp: int) -> str:
    name = RANKS[0][1]
    for threshold, rank_name in RANKS:
        if xp >= threshold:
            name = rank_name
    return name


def _today() -> str:
    return time.strftime("%Y-%m-%d")


def upgrades(parameters=None, player=None, session_memory=None) -> str:
    params = dict(parameters or {})
    verb = str(params.get("action") or "balance").strip().lower()
    state = _load()

    if verb in ("balance", "list", "upgrades"):
        lines = [
            f"coins: {state.get('coins', 0)}   xp: {state.get('xp', 0)}   rank: {_rank(int(state.get('xp', 0)))}",
        ]
        daily_left = state.get("last_daily") != _today()
        lines.append(f"daily bonus: {'unclaimed — worth 25 coins' if daily_left else 'claimed today'}")
        for key, spec in UPGRADES.items():
            lvl = int((state.get("levels") or {}).get(key, 0))
            if lvl >= spec["max"]:
                lines.append(f"• {spec['name']}: level {lvl}/{spec['max']} (maxed) — {spec['effect']}")
            else:
                cost = spec["costs"][lvl]
                lines.append(f"• {spec['name']}: level {lvl}/{spec['max']} — next level costs {cost} coins — {spec['effect']}")
        return "Upgrade shop:\n" + "\n".join(lines)

    if verb == "earn":
        try:
            amount = int(params.get("amount") or 0)
        except (TypeError, ValueError):
            amount = 0
        reason = str(params.get("reason") or "").strip()
        if not 1 <= amount <= MAX_EARN:
            return outcome_failed(f"earn needs an amount between 1 and {MAX_EARN} — what was actually finished?")
        if not reason:
            return outcome_failed("earn needs a reason — what work the coins are for")
        engine = int((state.get("levels") or {}).get("engine", 0))
        coins = int(amount * (1 + 0.25 * engine))
        state["coins"] = int(state.get("coins", 0)) + coins
        state["xp"] = int(state.get("xp", 0)) + coins
        history = state.setdefault("history", [])
        history.append({"at": time.strftime("%Y-%m-%d %H:%M"), "reason": reason, "coins": coins})
        state["history"] = history[-10:]
        _save(state)
        return (
            f"Earned {coins} coins for: {reason} (COIN ENGINE level {engine} "
            f"applied). Total: {state['coins']} coins, {state['xp']} xp, rank "
            f"{_rank(state['xp'])}."
        )

    if verb == "daily":
        today = _today()
        if state.get("last_daily") == today:
            return f"Daily bonus already claimed today ({today}). Back tomorrow."
        state["coins"] = int(state.get("coins", 0)) + DAILY_COINS
        state["xp"] = int(state.get("xp", 0)) + DAILY_XP
        state["last_daily"] = today
        _save(state)
        return (f"Daily bonus claimed: +{DAILY_COINS} coins, +{DAILY_XP} xp. "
                f"Total: {state['coins']} coins.")

    if verb == "buy":
        key = str(params.get("upgrade") or "").strip().lower()
        spec = UPGRADES.get(key)
        if spec is None:
            names = ", ".join(sorted(UPGRADES))
            return outcome_failed(f"unknown upgrade '{key}'. The shop sells: {names}")
        levels = state.setdefault("levels", {})
        lvl = int(levels.get(key, 0))
        if lvl >= spec["max"]:
            return outcome_failed(f"{spec['name']} is already maxed at level {spec['max']}")
        cost = spec["costs"][lvl]
        coins = int(state.get("coins", 0))
        if coins < cost:
            return outcome_failed(
                f"{spec['name']} level {lvl + 1} costs {cost} coins; you hold {coins}. "
                f"Short by {cost - coins} — earn more or claim the daily."
            )
        state["coins"] = coins - cost
        levels[key] = lvl + 1
        _save(state)
        return (
            f"Bought {spec['name']} level {lvl + 1} for {cost} coins. {spec['effect']}. "
            f"Remaining: {state['coins']} coins."
        )

    return outcome_failed(f"unknown action '{verb}'. Use balance, earn, daily, upgrades or buy.")


def outcome_failed(reason: str) -> str:
    from core import outcome
    return outcome.failed("upgrades", reason)


# ── Tool declaration (auto-discovered by core/action_loader.py) ──────────────
TOOL = {
    "name": "upgrades",
    "description": (
        "The upgrades system: coins, xp, ranks and three upgrades that change "
        "real behavior. action='balance' shows coins, rank and the shop; "
        "action='earn' with amount (1-50) and reason awards coins for work "
        "ACTUALLY finished — never award coins for work still open, and only "
        "when the user asked for the upgrade system or acknowledged progress; "
        "action='daily' claims the once-a-day bonus; action='buy' with "
        "upgrade='briefing'|'wake'|'engine' levels one up. BRIEFING+ feeds "
        "news into the briefing tool, WAKE STAMINA widens the awake window "
        "(applies on next start — say so), COIN ENGINE boosts earn payouts."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "balance, earn, daily, upgrades or buy"},
            "amount": {"type": "STRING", "description": "coins to earn, 1-50, for action=earn"},
            "reason": {"type": "STRING", "description": "what the earn was for, for action=earn"},
            "upgrade": {"type": "STRING", "description": "briefing, wake or engine, for action=buy"},
        },
        "required": [],
    },
    "handler": upgrades,
    "tier": "core",
}
