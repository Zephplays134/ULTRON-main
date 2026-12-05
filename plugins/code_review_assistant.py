"""Offline code review tool. It analyzes pasted source without executing it."""

PLUGIN = {
    "name": "code_review_assistant",
    "description": (
        "Review pasted source code for syntax errors (Python), security risks, "
        "maintainability, common bugs, and readability. Returns line-numbered "
        "findings and a heuristic quality indicator. Never executes code or "
        "modifies files. Supply source, language, and optional review focus."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "source": {"type": "STRING", "description": "Source code to review."},
            "language": {"type": "STRING", "description": "Programming language; defaults to python."},
            "focus": {"type": "STRING", "description": "Optional focus such as security, performance, bugs, or readability."},
        },
        "required": ["source"],
    },
    "tier": "core",
    "brief": "Review code for bugs, security, and maintainability; never execute it.",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    if not isinstance(parameters, dict):
        return "Code review requires an object of parameters."
    source = parameters.get("source")
    if not isinstance(source, str):
        return "Please provide source code as text."
    if len(source) > 100_000:
        return "Code review is limited to 100,000 characters per request."
    language = parameters.get("language", "python")
    focus = parameters.get("focus", "general")
    if not isinstance(language, str) or not isinstance(focus, str):
        return "Language and focus must be text."
    try:
        from core.code_review_engine import review_code, format_code_review
        report = format_code_review(review_code(source, language, focus))
        if player is not None:
            try:
                player.show_content("CODE REVIEW", report)
            except Exception:
                pass
            try:
                player.write_log("SYS: Code review completed; source was not executed.")
            except Exception:
                pass
        return report
    except Exception as exc:
        return f"Code review unavailable: {type(exc).__name__}: {exc}"
