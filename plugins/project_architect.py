"""Project architect: plans software before implementation, without file changes."""
PLUGIN = {
    "name": "project_architect",
    "description": (
        "Create a practical software project blueprint from an idea. Use when "
        "the user asks to plan, architect, structure, scope, or roadmap a new "
        "app or a major feature. Returns MVP scope, architecture, file tree, "
        "interfaces, security, tests, milestones, risks, and first task. "
        "Planning only: never creates files, installs packages, or runs code."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "idea": {"type": "STRING", "description": "What the software or feature should do."},
            "language": {"type": "STRING", "description": "Preferred programming language; defaults to Python."},
            "platform": {"type": "STRING", "description": "Target platform such as Windows desktop, web, Android, iOS, or Roblox."},
            "context": {"type": "STRING", "description": "Optional existing project notes or relevant source snippets."},
            "constraints": {"type": "STRING", "description": "Optional limits such as offline support, no API key, or dependencies to avoid."},
        },
        "required": ["idea"],
    },
    "tier": "extra",
    "brief": "Plan a software project: MVP, architecture, file tree, interfaces, tests, milestones, and risks. No files changed.",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    if not isinstance(parameters, dict):
        return "Please describe the project you want planned."
    try:
        from core.project_architect_engine import generate_project_blueprint
        result = generate_project_blueprint(
            parameters.get("idea", ""),
            parameters.get("language", "Python"),
            parameters.get("platform", "desktop"),
            parameters.get("context", ""),
            parameters.get("constraints", ""),
        )
        if player is not None:
            try:
                player.show_content("ULTRON PROJECT ARCHITECT", result)
            except Exception:
                pass
            try:
                player.write_log("SYS: Project blueprint generated; no files were created or changed.")
            except Exception:
                pass
            return "Your project blueprint is ready in the ULTRON panel. No project files were changed."
        return result[:12_000]
    except (TypeError, ValueError) as exc:
        return f"Project plan not accepted: {exc}"
    except Exception as exc:
        return f"Project architect unavailable: {type(exc).__name__}: {str(exc)[:180]}"
