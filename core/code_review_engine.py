"""Offline, non-executing code review helpers for ULTRON.

Python source is parsed with ast; it is never imported, evaluated, or run.
Other languages receive safe text-level checks only.
"""
from __future__ import annotations

import ast
import re
from collections import Counter


_SECRET_PATTERNS = (
    (re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*['\"][^'\"]{8,}['\"]"), "Possible hard-coded credential"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "Possible API token"),
)
_RISK_PATTERNS = (
    (re.compile(r"\beval\s*\("), "Dynamic eval() can execute untrusted input"),
    (re.compile(r"\bexec\s*\("), "Dynamic exec() can execute untrusted input"),
    (re.compile(r"\bpickle\.loads?\s*\("), "Unpickling untrusted data can execute code"),
    (re.compile(r"shell\s*=\s*True"), "Shell execution increases command-injection risk"),
)


def _add(findings: list[dict], severity: str, line: int, message: str) -> None:
    findings.append({"severity": severity, "line": max(1, int(line or 1)), "message": message})


def review_code(source: str, language: str = "python", focus: str = "general") -> dict:
    """Review source text without executing it. Returns structured findings."""
    if not isinstance(source, str):
        raise TypeError("source must be text")
    if not isinstance(language, str) or not isinstance(focus, str):
        raise TypeError("language and focus must be text")

    lang = language.strip().lower()
    findings: list[dict] = []
    lines = source.splitlines()

    for pattern, message in _SECRET_PATTERNS:
        for match in pattern.finditer(source):
            line = source.count("\n", 0, match.start()) + 1
            _add(findings, "HIGH", line, message + "; move it to a protected environment variable or secret store.")
    for pattern, message in _RISK_PATTERNS:
        for match in pattern.finditer(source):
            line = source.count("\n", 0, match.start()) + 1
            _add(findings, "HIGH", line, message + "; validate inputs and prefer safer APIs.")

    if lang in ("py", "python", "python3"):
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            _add(findings, "BLOCKER", exc.lineno or 1, f"Python syntax error: {exc.msg}.")
            return _result(lang, focus, lines, findings, syntax_valid=False)

        function_names = Counter(
            node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        )
        for name, count in function_names.items():
            if count > 1:
                _add(findings, "MEDIUM", 1, f"Function name '{name}' is defined more than once; verify the override is intentional.")

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                _add(findings, "MEDIUM", node.lineno, "Bare except catches every exception; catch specific errors where possible.")
            elif isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names):
                _add(findings, "LOW", node.lineno, "Wildcard import hides the names this module depends on.")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for default in node.args.defaults:
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        _add(findings, "HIGH", node.lineno, f"Function '{node.name}' uses a mutable default argument; use None and create it inside the function.")
                        break
                branch_count = sum(
                    isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.BoolOp, ast.Match))
                    for child in ast.walk(node)
                )
                if branch_count >= 12:
                    _add(findings, "MEDIUM", node.lineno, f"Function '{node.name}' has many control-flow branches ({branch_count}); consider splitting it into smaller functions.")

        for index, line in enumerate(lines, start=1):
            if len(line) > 100:
                _add(findings, "LOW", index, f"Long line ({len(line)} characters); consider wrapping it for readability.")
            if "TODO" in line or "FIXME" in line:
                _add(findings, "INFO", index, "Unresolved TODO/FIXME marker.")
        syntax_valid = True
    else:
        syntax_valid = None
        if not source.strip():
            _add(findings, "INFO", 1, "No source code was supplied.")
        _add(findings, "INFO", 1, f"Language '{language}' received text-level checks only; no compiler or interpreter was invoked.")

    return _result(lang, focus, lines, findings, syntax_valid=syntax_valid)


def _result(language: str, focus: str, lines: list[str], findings: list[dict], syntax_valid) -> dict:
    rank = {"BLOCKER": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    findings.sort(key=lambda item: (rank.get(item["severity"], 9), item["line"], item["message"]))
    counts = Counter(item["severity"] for item in findings)
    score = max(0, 100 - counts["BLOCKER"] * 35 - counts["HIGH"] * 15 - counts["MEDIUM"] * 7 - counts["LOW"] * 2)
    return {
        "language": language,
        "focus": focus,
        "line_count": len(lines),
        "syntax_valid": syntax_valid,
        "quality_score": score,
        "finding_count": len(findings),
        "severity_counts": dict(counts),
        "findings": findings,
        "execution": "Source was analyzed as text only; no code was executed.",
    }


def format_code_review(report: dict) -> str:
    """Format a readable review suitable for the ULTRON HUD."""
    syntax = report.get("syntax_valid")
    syntax_text = "valid" if syntax is True else ("invalid" if syntax is False else "not checked")
    lines = [
        "ULTRON CODE REVIEW",
        f"Language: {report.get('language', 'unknown')}",
        f"Focus: {report.get('focus', 'general')}",
        f"Python syntax: {syntax_text}",
        f"Quality indicator: {report.get('quality_score', 0)}/100 (heuristic, not a benchmark)",
        f"Lines reviewed: {report.get('line_count', 0)}",
        f"Findings: {report.get('finding_count', 0)}",
    ]
    for finding in report.get("findings", []):
        lines.append(f"[{finding['severity']}] Line {finding['line']}: {finding['message']}")
    if not report.get("findings"):
        lines.append("No issues found by the available static checks.")
    lines.append(report.get("execution", "No code was executed."))
    return "\n".join(lines)
