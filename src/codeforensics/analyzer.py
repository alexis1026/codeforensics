"""Ejecuta las reglas sobre un archivo y devuelve hallazgos normalizados."""

from __future__ import annotations

import ast
from pathlib import Path

from .models import SEVERITY_ORDER, Config, Finding
from .rules import RULES, Context


def analyze_source(source: str, config: Config | None = None, filename: str = "<string>") -> list[Finding]:
    config = config or Config()
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        return [Finding("0.00", "P1", "Error de sintaxis", "Crítica", "Alta", exc.lineno or 1,
                        (exc.text or "").strip()[:80], "Python", f"No se pudo analizar: {exc.msg}")]
    ctx = Context(source, tree, config)
    findings: list[Finding] = []
    for spec in RULES:
        if spec.rule_id in config.disabled_rules:
            continue
        for item in spec.fn(ctx):
            line, message = item[0], item[1]
            evidence = ctx.lines[line - 1].strip() if 0 < line <= len(ctx.lines) else ""
            findings.append(Finding(
                rule_id=spec.rule_id, practice=spec.practice, title=spec.title,
                severity=spec.severity, confidence="Media" if spec.heuristic else "Alta",
                line=line, evidence=evidence[:100], reference=spec.reference, message=message,
            ))
    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.line, f.rule_id))
    return findings


def analyze_file(path: str | Path, config: Config | None = None) -> list[Finding]:
    path = Path(path)
    return analyze_source(path.read_text(encoding="utf-8-sig", errors="replace"), config, str(path))
