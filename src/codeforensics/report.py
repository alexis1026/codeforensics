"""Reportes en Markdown y JSON."""

from __future__ import annotations

import json
from datetime import date

from .models import PRACTICES, Finding


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _table(findings: list[Finding], limit: int = 30) -> str:
    if not findings:
        return "_Sin hallazgos._\n"
    rows = ["| ID | Sev. | Conf. | Línea | Evidencia | Referencia | Problema |",
            "|---|---|---|---|---|---|---|"]
    for f in findings[:limit]:
        rows.append(f"| {f.rule_id} | {f.severity} | {f.confidence} | {f.line} | `{_cell(f.evidence[:60])}` "
                    f"| {_cell(f.reference)} | {_cell(f.message)} |")
    if len(findings) > limit:
        rows.append(f"| … | | | | | | y {len(findings) - limit} hallazgos más (ver salida JSON) |")
    return "\n".join(rows) + "\n"


def to_markdown(result: dict) -> str:
    findings = [Finding(**f) for f in result["findings"]]
    sc, origin = result["score"], result.get("origin")
    errors = [f for f in findings if f.practice in {"P1", "P2"}]
    practices = [f for f in findings if f.practice == "P3"]
    e, p = sc["errors_by_severity"], sc["practices_by_severity"]
    out = [f"# Reporte de auditoría: `{result['file']}`", ""]
    out += ["## 1. Ficha", "",
            f"- Lenguaje: Python · Líneas de código: {result['code_lines']} · Fecha: {date.today().isoformat()}",
            f"- Reglas evaluadas: {result['rules_evaluated']} (P1 Fiabilidad, P2 Seguridad, P3 Mantenibilidad)", ""]
    worst = ", ".join(f"{f.rule_id} {f.title} (L{f.line})" for f in findings[:3]) or "ninguno"
    out += ["## 2. Resumen", "",
            f"- **Veredicto:** {sc['verdict']}" + (" (regla de veto: hay hallazgos críticos de seguridad)" if sc["veto_applied"] else ""),
            f"- **Hallazgos más graves:** {worst}"]
    if origin:
        out.append(f"- **Probabilidad de IA:** {origin['probability']} % (confianza: {origin['confidence']})")
    out += ["", "## 3. Tablero de puntajes", "", "| Indicador | Resultado |", "|---|---|"]
    if origin:
        out.append(f"| Probabilidad de IA | {origin['probability']} % |")
    out += [f"| Errores (Crít / Alta / Media / Baja) | {e['Crítica']} / {e['Alta']} / {e['Media']} / {e['Baja']} |",
            f"| Malas prácticas (Alta / Media / Baja) | {p['Alta'] + p['Crítica']} / {p['Media']} / {p['Baja']} |",
            f"| Fiabilidad y Seguridad | {sc['reliability_security']} / 100 |",
            f"| Mantenibilidad | {sc['maintainability']} / 100 |",
            f"| **Calidad Global** | **{sc['global']} / 10** |",
            f"| **Veredicto** | **{sc['verdict']}** |", ""]
    if origin:
        out += ["## 4. A. Origen del código", "",
                f"**Probabilidad de IA:** {origin['probability']} % · **Confianza:** {origin['confidence']} · "
                f"**Lectura:** {origin['category']}", "",
                "| ID | Señal | Dirección | Evidencia | Pts |", "|---|---|---|---|---|"]
        shown = [s for s in origin["signals"] if s["intensity"] > 0 or (s["evidence"] and s["id"] == "S9")]
        for s in sorted(shown, key=lambda s: -abs(s["points"])):
            out.append(f"| {s['id']} | {_cell(s['name'])} | {s['direction']} | {_cell('; '.join(s['evidence']))[:110]} | {s['points']:+} |")
        skipped = [s["id"] for s in origin["signals"] if not s["evaluated"]]
        if not shown:
            out.append("| | Sin señales relevantes | | | |")
        out += ["", f"> {origin['warning']}"]
        if skipped:
            out.append(f"> Señales no evaluadas (faltan datos o herramientas): {', '.join(skipped)}.")
        out.append("")
    out += ["## 5. B. Errores (P1 Fiabilidad y P2 Seguridad)", "", _table(errors),
            "## 6. C. Malas prácticas (P3 Mantenibilidad)", "", _table(practices)]
    limits = ["Análisis estático de un solo archivo: el código no se ejecuta ni se valida la lógica de negocio.",
              "Las reglas marcadas con confianza Media son heurísticas y pueden generar falsos positivos."]
    if origin and origin["notes"]:
        limits.append("Origen IA: " + "; ".join(origin["notes"]) + ".")
    out += ["## 7. Limitaciones", ""] + [f"- {x}" for x in limits] + [""]
    return "\n".join(out)


def to_json(results: list[dict]) -> str:
    return json.dumps(results if len(results) != 1 else results[0], ensure_ascii=False, indent=2)
