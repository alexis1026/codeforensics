"""Interfaz de linea de comandos."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .ai_origin import analyze_origin
from .analyzer import analyze_source
from .models import Config
from .report import to_json, to_markdown
from .rules import RULES
from .scoring import score

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist", ".tox"}


def collect_files(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files += sorted(f for f in p.rglob("*.py") if not SKIP_DIRS & set(f.parts))
        elif p.is_file():
            files.append(p)
        else:
            print(f"Aviso: no existe {raw}", file=sys.stderr)
    return files


def audit(path: Path, config: Config, with_origin: bool = True, online: bool = False,
          use_git: bool = True, practices: set[str] | None = None) -> dict:
    source = path.read_text(encoding="utf-8-sig", errors="replace")
    findings = analyze_source(source, config, str(path))
    if practices:
        findings = [f for f in findings if f.practice in practices]
    code_lines = sum(1 for ln in source.splitlines() if ln.strip() and not ln.strip().startswith("#"))
    result = {
        "file": str(path),
        "code_lines": code_lines,
        "rules_evaluated": len([r for r in RULES if r.rule_id not in config.disabled_rules
                                and (not practices or r.practice in practices)]),
        "findings": [f.to_dict() for f in findings],
        "score": score(findings, code_lines),
        "origin": analyze_origin(source, path, online=online, use_git=use_git, config=config) if with_origin else None,
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="codeforensics",
                                     description="Auditor de código Python: fiabilidad, seguridad, mantenibilidad y origen IA.")
    parser.add_argument("--version", action="version", version=f"codeforensics {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analizar", help="Analiza archivos o carpetas .py")
    a.add_argument("rutas", nargs="+")
    a.add_argument("--formato", choices=["md", "json"], default="md")
    a.add_argument("--salida", help="Archivo de salida (por defecto, pantalla)")
    a.add_argument("--sin-origen", action="store_true", help="No estimar el origen IA")
    a.add_argument("--online", action="store_true", help="Verificar paquetes importados en PyPI (requiere red)")
    a.add_argument("--sin-git", action="store_true", help="No consultar el historial git")
    a.add_argument("--practicas", default="P1,P2,P3", help="Prácticas a evaluar, p. ej. P1,P2")
    a.add_argument("--config", help="Archivo JSON con umbrales y reglas desactivadas")
    a.add_argument("--fallar-en", choices=["Crítica", "Alta", "Media", "nunca"], default="nunca",
                   help="Código de salida 1 si hay hallazgos de esta severidad o mayor")
    r = sub.add_parser("reglas", help="Lista las reglas disponibles")
    r.add_argument("--formato", choices=["md", "json"], default="md")
    args = parser.parse_args(argv)

    if args.cmd == "reglas":
        rows = [{"id": s.rule_id, "practica": s.practice, "titulo": s.title, "severidad": s.severity,
                 "referencia": s.reference, "heuristica": s.heuristic} for s in sorted(RULES, key=lambda x: x.rule_id)]
        if args.formato == "json":
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            print("| ID | Práctica | Regla | Severidad | Referencia |\n|---|---|---|---|---|")
            for x in rows:
                print(f"| {x['id']} | {x['practica']} | {x['titulo']}{' †' if x['heuristica'] else ''} | {x['severidad']} | {x['referencia']} |")
            print("\n† heurística (confianza media)")
        return 0

    config = Config.from_dict(json.loads(Path(args.config).read_text(encoding="utf-8-sig"))) if args.config else Config()
    files = collect_files(args.rutas)
    if not files:
        print("No se encontraron archivos .py", file=sys.stderr)
        return 2
    practices = {p.strip().upper() for p in args.practicas.split(",") if p.strip()}
    results = [audit(f, config, not args.sin_origen, args.online, not args.sin_git, practices) for f in files]
    text = to_json(results) if args.formato == "json" else "\n\n---\n\n".join(to_markdown(x) for x in results)
    if args.salida:
        Path(args.salida).write_text(text, encoding="utf-8")
        print(f"Reporte escrito en {args.salida}")
    else:
        print(text)
    if args.fallar_en != "nunca":
        order = ["Crítica", "Alta", "Media"]
        limit = order.index(args.fallar_en)
        if any(f["severity"] in order[: limit + 1] for x in results for f in x["findings"]):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
