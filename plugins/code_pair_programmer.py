"""Interactive coding copilot for explanations, debugging, generation and tests.

Works only with text supplied in the request. It never reads project files,
writes files, runs generated code, or installs dependencies.
"""
PLUGIN = {
    "name": "code_pair_programmer",
    "description": (
        "Help write and improve code from a request and optional pasted source. "
        "Modes: generate, explain, debug, optimize, tests, review. Supports a "
        "user-selected language and optional framework. Shows the complete "
        "proposal in the ULTRON panel. Never reads or writes project files and "
        "never executes generated or supplied code."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "request": {"type": "STRING", "description": "What you want ULTRON to build, explain, fix, optimize, test, or review."},
            "mode": {"type": "STRING", "description": "generate, explain, debug, optimize, tests, or review. Defaults to generate."},
            "language": {"type": "STRING", "description": "Programming language, defaults to Python."},
            "source": {"type": "STRING", "description": "Optional source code pasted by the user."},
            "framework": {"type": "STRING", "description": "Optional framework or test runner, such as React, Roblox Luau, pytest, or unittest."},
        },
        "required": ["request"],
    },
    "tier": "core",
    "brief": "Generate, explain, debug, optimize, test, or review pasted code; never execute or save it.",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    if not isinstance(parameters, dict):
        return "Please provide a coding request."
    request = parameters.get("request", "")
    mode = parameters.get("mode", "generate")
    language = parameters.get("language", "python")
    source = parameters.get("source", "")
    framework = parameters.get("framework", "")
    try:
        from core.code_pair_engine import generate_coding_help
        result = generate_coding_help(request, mode, language, source, framework)
        if player is not None:
            try:
                player.show_content("ULTRON CODING COPILOT", result)
            except Exception:
                pass
            try:
                player.write_log(f"SYS: Coding copilot completed '{str(mode)[:24]}'; no code was executed or saved.")
            except Exception:
                pass
            return f"Your {mode} coding proposal is ready in the ULTRON panel. No files were changed and no code was executed."
        return result[:12_000]
    except (TypeError, ValueError) as exc:
        return f"Coding request not accepted: {exc}"
    except Exception as exc:
        return f"Coding copilot unavailable: {type(exc).__name__}: {str(exc)[:180]}"
