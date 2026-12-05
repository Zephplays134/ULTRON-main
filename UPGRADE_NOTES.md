# ULTRON subsystem upgrade notes

This branch contains a staged, reviewable system-health, performance-analysis, code-review, and reliability upgrade.
It does not replace the configured language model or install software on the host.

## Added and improved

- **System telemetry:** read-only disk capacity, cumulative network counters, battery status, and threshold monitoring alongside existing CPU/RAM/GPU/temperature readings.
- **Performance Center:** a lightweight analysis engine and plugin identify the strongest measurable CPU, memory, disk, or thermal pressure, report available telemetry, and give prioritized recommendations.
- **Coding Copilot — Code Pair Programmer:** a model-backed assistant for generating focused code, explaining supplied code, debugging, optimizing, writing tests, and reviewing snippets in a selected language/framework. It uses ULTRON’s configured model through `core.gemini`, bounds input size, treats pasted source as untrusted data, and displays proposals in the HUD. It never reads or writes project files and never executes supplied or generated code.
- **Project Architect:** a model-backed planning plugin that turns an idea into an MVP scope, architecture, proposed file tree, interfaces, security/reliability notes, test plan, milestones, and risks. It uses the configured provider through `core.gemini`, bounds input sizes, treats supplied context as untrusted reference material, and produces a plan only; it never creates files or runs code.
- **Coding Assistant — Code Review:** an offline plugin reviews pasted source, reports line-numbered Python syntax errors, flags common maintainability issues and risky patterns, and provides a heuristic quality indicator. Python is parsed with the standard-library AST; source is never imported, evaluated, or run. Other languages receive text-level checks only.
- **Diagnostics:** a plugin reports machine and Python-environment health without listing user files, process names, credentials, or conversation content.
- **Subsystem readiness:** one report checks the AI, speech, memory, automation, desktop integration, recovery, and HUD modules.
- **Automation safety visibility:** a read-only plugin shows the pending confirmation title and a short list of reversible actions. It never confirms, cancels, runs, or undoes anything.
- **Memory persistence:** long-term memory is written to a same-directory temporary file and atomically replaced, reducing the chance of a partial JSON store after an interrupted write.
- **Voice playback:** playback state is lock-protected; UI callback failures are isolated so they cannot prevent playback cleanup. Regression tests cover callback and engine failures, and stop-state cleanup.
- **Cross-platform tests:** targeted regression tests run on Windows and Ubuntu with Python 3.11, including the code review engine, code pair programmer, and project architect.

## Run the checks

From the repository root, in the same Python environment used by ULTRON:

```powershell
python -m unittest discover -s tests -p "test_system_*.py" -v
python -m unittest discover -s tests -p "test_code_review_engine.py" -v
python -m unittest discover -s tests -p "test_code_pair_engine.py" -v
python -m unittest discover -s tests -p "test_project_architect_engine.py" -v
python -m unittest discover -s tests -p "test_subsystem_health.py" -v
python -m unittest discover -s tests -p "test_memory_atomic.py" -v
python -m unittest discover -s tests -p "test_automation_safety_status.py" -v
python -m unittest discover -s tests -p "test_tts_player.py" -v
```

The GitHub Actions workflow runs these targeted checks on Windows and Ubuntu. They do not need real API keys or a live audio device.

## Safety boundaries

- Diagnostics and Performance Center are read-only. They do not repair, optimize, install, delete, terminate processes, or change OS settings.
- Code Review never executes submitted code, imports submitted modules, or modifies project files. Findings are static heuristics, not a guarantee that code is secure or bug-free.
- Performance scores are telemetry pressure indicators, not benchmark claims or guarantees of a speed multiplier.
- API keys and memory contents are not printed by health reports.
- Irreversible operations remain behind the existing interface confirmation gate.
- The upgrade is on `upgrade/windows-system-health-v1`; `main` is not changed.
- Passing CI means the targeted checks pass in clean CI environments. It does not prove every optional hardware driver, provider, audio device, or desktop automation path works on every PC.

## Before merging

Review the branch diff, then run the app on the target Windows computer and verify its actual provider, microphone, speaker, GPU, and desktop-control configuration. Merge only after that manual acceptance test.
