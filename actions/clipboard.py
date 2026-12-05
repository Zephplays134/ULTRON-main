"""
actions/clipboard.py — the Clipboard Intelligence tool.

MarkVII 100 R2. The HUD already watched the clipboard on its own: gui's
ClipboardPanel pops up when text is copied and offers translate, summarize,
explain and correct. What it could not do was let the assistant reach the
clipboard itself during a conversation. This tool closes that gap.

The division of labor is deliberate: the tool does the mechanical part
(read, write, clear) and returns what it found; the assistant does the
smart part (summarize, translate, explain, correct) in its own reply,
where it can see the user's actual request. No model call lives here.
"""

from __future__ import annotations

from core.lazyimport import LazyModule, installed

_HAS_PYPERCLIP = installed("pyperclip")
pyperclip = LazyModule("pyperclip")

# A runaway clipboard read should never flood the conversation. Twenty
# thousand characters is plenty for a document excerpt; anything longer is
# returned truncated with a note saying so.
MAX_CHARS = 20000


def clipboard(parameters: dict, **_ctx) -> str:
    action = (parameters.get("action") or "read").strip().lower()

    if not _HAS_PYPERCLIP:
        return "The clipboard tool needs pyperclip. Run: pip install pyperclip"

    try:
        if action == "read":
            text = pyperclip.paste() or ""
            if not text.strip():
                return "The clipboard is empty — nothing has been copied since it was last cleared."
            words = len(text.split())
            shown = text[:MAX_CHARS]
            more = ("" if len(text) <= MAX_CHARS
                    else f"\n\n(Truncated: the clipboard holds {len(text)} characters; showing the first {MAX_CHARS}.)")
            return (
                f"Clipboard contents ({len(text)} characters, {words} words):\n\n"
                f"{shown}{more}\n\n"
                "(This is what the user last copied. Do the smart part yourself in "
                "your reply — summarize, translate, explain or correct it as they asked.)"
            )

        if action == "copy":
            text = parameters.get("text")
            if text is None or not str(text).strip():
                return "action=copy needs 'text' — what should land on the clipboard."
            pyperclip.copy(str(text))
            return f"Copied to the clipboard ({len(str(text))} characters). Paste it wherever it belongs."

        if action == "clear":
            pyperclip.copy("")
            return "Clipboard cleared."

        return f"Unknown action '{action}'. Use read, copy or clear."

    except Exception as e:
        return f"Clipboard action failed: {type(e).__name__}: {e}"


TOOL = {
    "name": "clipboard",
    "description": (
        "Reads, writes and clears the system clipboard. action='read' returns "
        "what the user last copied — then do the smart part yourself in your "
        "reply: summarize it, translate it, explain it or correct it, as they "
        "asked. action='copy' puts 'text' on the clipboard exactly as given "
        "(the HUD's Clipboard Intelligence panel reacts to clipboard changes "
        "on its own). action='clear' empties the clipboard."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "read, copy or clear"},
            "text": {
                "type": "STRING",
                "description": "what to put on the clipboard, for action=copy",
            },
        },
        "required": ["action"],
    },
    "handler": clipboard,
    "tier": "core",
}
