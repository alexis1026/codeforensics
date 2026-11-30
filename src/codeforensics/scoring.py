"""Puntuacion: formulas definidas en la skill (version software)."""

from __future__ import annotations

from .models import Finding

ERROR_PENALTY = {"Crítica": 20, "Alta": 10, "Media": 4, "Baja": 1, "Info": 0}
PRACTICE_PENALTY = {"Crítica": 5, "Alta": 5, "Media": 2, "Baja": 0.5, "Info": 0}


def verdict(score10: float) -> str:
    if score10 >= 9.0:
        return "Excelente"
    if score10 >= 7.5:
        return "Bueno"
    if score10 >= 6.0:
        return "Aceptable"
    if score10 >= 4.0:
        return "Deficiente"
    return "Crítico"


def count_by_severity(findings: list[Finding]) -> dict:
    counts = {"Crítica": 0, "Alta": 0, "Media": 0, "Baja": 0, "Info": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def score(findings: list[Finding], code_lines: int) -> dict:
    """Errores = P1 + P2 (fiabilidad y seguridad); malas practicas = P3."""
    errors = [f for f in findings if f.practice in {"P1", "P2"}]
    practices = [f for f in findings if f.practice == "P3"]
    err_pen = sum(ERROR_PENALTY[f.severity] for f in errors)
    prac_pen = sum(PRACTICE_PENALTY[f.severity] for f in practices)
    if code_lines < 100:
        prac_pen = min(prac_pen, 40)
    reliability = max(0.0, 100 - err_pen)
    maintainability = max(0.0, 100 - prac_pen)
    global10 = round((0.55 * reliability + 0.45 * maintainability) / 10, 1)
    result = verdict(global10)
    veto = any(f.practice == "P2" and f.severity == "Crítica" for f in findings)
    if veto and result in {"Excelente", "Bueno", "Aceptable"}:
        result = "Deficiente"
    return {
        "reliability_security": round(reliability, 1),
        "maintainability": round(maintainability, 1),
        "global": global10,
        "verdict": result,
        "veto_applied": veto,
        "errors_by_severity": count_by_severity(errors),
        "practices_by_severity": count_by_severity(practices),
        "by_practice": {p: len([f for f in findings if f.practice == p]) for p in ("P1", "P2", "P3")},
    }
