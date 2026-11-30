"""Evaluacion de las 42 reglas: fragmentos, programas por dominio y linea base.

Uso (desde la raiz del repositorio):
    python eval/run_rules.py --out eval/resultados/reglas.json

Requiere ruff, pylint y bandit instalados para la comparacion con la linea base.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from fragments import FRAGMENTS, augment  # noqa: E402

from codeforensics.analyzer import analyze_source  # noqa: E402
from codeforensics.rules import RULES  # noqa: E402

# Codigos equivalentes en herramientas conocidas (ver documentacion de cada herramienta).
MAP = {
    "1.01": {"ruff": ["E722"], "pylint": ["W0702"]},
    "1.02": {"ruff": ["BLE001"], "pylint": ["W0718"]},
    "1.03": {"ruff": ["S110", "S112"], "bandit": ["B110", "B112"]},
    "1.04": {"ruff": ["TRY002"], "pylint": ["W0719"]},
    "1.05": {"ruff": ["B012"], "pylint": ["W0150"]},
    "1.06": {"ruff": ["SIM115"], "pylint": ["R1732"]},
    "1.08": {"ruff": ["B006"], "pylint": ["W0102"]},
    "1.10": {"ruff": ["E711", "E712", "F632"], "pylint": ["C0121", "R0123"]},
    "2.01": {"ruff": ["S105", "S106", "S107"], "bandit": ["B105", "B106", "B107"]},
    "2.02": {"ruff": ["S107"], "bandit": ["B107"]},
    "2.03": {"ruff": ["S608"], "bandit": ["B608"]},
    "2.04": {"ruff": ["S307", "S102"], "pylint": ["W0123", "W0122"], "bandit": ["B307", "B102"]},
    "2.05": {"ruff": ["S602", "S605"], "bandit": ["B602", "B605"]},
    "2.06": {"ruff": ["S301", "S302"], "bandit": ["B301", "B302"]},
    "2.07": {"ruff": ["S506"], "bandit": ["B506"]},
    "2.08": {"ruff": ["S324"], "bandit": ["B324"]},
    "2.09": {"ruff": ["S311"], "bandit": ["B311"]},
    "2.10": {"ruff": ["S501"], "bandit": ["B501"]},
    "2.11": {"ruff": ["S201"], "bandit": ["B201"]},
    "2.13": {"ruff": ["S103"], "bandit": ["B103"]},
    "2.14": {"ruff": ["S113"], "bandit": ["B113"]},
    "3.02": {"ruff": ["PLR0913"], "pylint": ["R0913"]},
    "3.03": {"ruff": ["C901"]},
    "3.04": {"pylint": ["R1702"]},
    "3.05": {"ruff": ["PLR0912", "PLR0915"], "pylint": ["R0912", "R0915"]},
    "3.06": {"pylint": ["R0904"]},
    "3.07": {"pylint": ["C0103"]},
    "3.08": {"ruff": ["N802", "N806", "N801"], "pylint": ["C0103"]},
    "3.09": {"ruff": ["PLR2004"]},
    "3.10": {"ruff": ["PLW0603"], "pylint": ["W0603"]},
    "3.11": {"ruff": ["F401", "F403"], "pylint": ["W0611", "W0401"]},
    "3.13": {"ruff": ["ERA001"]},
    "3.14": {"ruff": ["D103", "D101", "D102"], "pylint": ["C0116", "C0115"]},
}
TOOLS = ("ruff", "pylint", "bandit")
PRACTICE = {r.rule_id: r.practice for r in RULES}


def run_tools(directory: Path) -> dict:
    """Devuelve {tool: {nombre_archivo: set(codigos)}} ejecutando cada herramienta sobre la carpeta."""
    out = {t: defaultdict(set) for t in TOOLS}
    r = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--select", "ALL",
                        "--output-format", "json", str(directory)], capture_output=True, text=True)
    for item in json.loads(r.stdout or "[]"):
        out["ruff"][Path(item["filename"]).name].add(item["code"])
    r = subprocess.run([sys.executable, "-m", "pylint", "--output-format=json", "--score=n", "--enable=all",
                        "--disable=I,E0401,E0611,R0801", "--jobs=1", *map(str, sorted(directory.glob("*.py")))],
                       capture_output=True, text=True)
    for item in json.loads(r.stdout or "[]"):
        out["pylint"][Path(item["path"]).name].add(item["message-id"])
    r = subprocess.run([sys.executable, "-m", "bandit", "-r", str(directory), "-f", "json", "-q"],
                       capture_output=True, text=True)
    for item in json.loads(r.stdout or "{}").get("results", []):
        out["bandit"][Path(item["filename"]).name].add(item["test_id"])
    return out


def detected_by(tool_codes: dict, tool: str, filename: str, rule_id: str) -> bool:
    wanted = set(MAP.get(rule_id, {}).get(tool, []))
    return bool(wanted & tool_codes[tool].get(filename, set()))


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": None if p is None else round(p, 3),
            "recall": None if r is None else round(r, 3),
            "f1": None if f is None else round(f, 3)}


def eval_fragments():
    tmp = Path(tempfile.mkdtemp(prefix="cf_frag_"))
    for rid, pair in FRAGMENTS.items():
        for kind in ("pos", "neg"):
            (tmp / f"r{rid.replace('.', '_')}_{kind}.py").write_text(augment(pair[kind]), encoding="utf-8")
    tools = run_tools(tmp)
    rows = {}
    for rid in sorted(FRAGMENTS):
        row = {"practica": PRACTICE[rid]}
        for kind in ("pos", "neg"):
            name = f"r{rid.replace('.', '_')}_{kind}.py"
            ours = rid in {f.rule_id for f in analyze_source(augment(FRAGMENTS[rid][kind]))}
            row[f"codeforensics_{kind}"] = ours
            for t in TOOLS:
                row[f"{t}_{kind}"] = detected_by(tools, t, name, rid) if MAP.get(rid, {}).get(t) else None
        rows[rid] = row
    return rows


def eval_programs():
    prog_dir = ROOT / "programs"
    labels = {k.split("/")[1]: set(v) for k, v in json.load(open(ROOT / "labels.json", encoding="utf-8")).items()
              if not k.startswith("_")}
    tools = run_tools(prog_dir)
    counts = {name: {"tp": 0, "fp": 0, "fn": 0} for name in ("codeforensics", *TOOLS, "union_3_herramientas")}
    per_rule = defaultdict(lambda: defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0}))
    for filename, expected in labels.items():
        source = (prog_dir / filename).read_text(encoding="utf-8")
        ours = {f.rule_id for f in analyze_source(source)}
        for rid in sorted(set(PRACTICE)):
            truth = rid in expected
            preds = {"codeforensics": rid in ours}
            for t in TOOLS:
                preds[t] = detected_by(tools, t, filename, rid)
            preds["union_3_herramientas"] = any(preds[t] for t in TOOLS)
            for name, pred in preds.items():
                key = "tp" if (pred and truth) else "fp" if (pred and not truth) else "fn" if (truth and not pred) else None
                if key:
                    counts[name][key] += 1
                    per_rule[rid][name][key] += 1
    summary = {name: prf(**c) for name, c in counts.items()}
    by_practice = {}
    for practice in ("P1", "P2", "P3"):
        by_practice[practice] = {}
        for name in counts:
            agg = {"tp": 0, "fp": 0, "fn": 0}
            for rid, cs in per_rule.items():
                if PRACTICE[rid] == practice and name in cs:
                    for k in agg:
                        agg[k] += cs[name][k]
            by_practice[practice][name] = prf(**agg)
    return {"global": summary, "por_practica": by_practice,
            "etiquetas_totales": sum(len(v) for v in labels.values()),
            "archivos": len(labels)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    args = ap.parse_args()
    frag = eval_fragments()
    prog = eval_programs()
    cover = {t: len([r for r in MAP if MAP[r].get(t)]) for t in TOOLS}
    union_cover = len(MAP)
    result = {"cobertura_reglas": {"total": len(PRACTICE), "con_equivalente_en_alguna_herramienta": union_cover, **cover},
              "fragmentos": frag, "programas": prog}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(json.dumps({"cobertura": result["cobertura_reglas"], "programas": prog["global"]}, ensure_ascii=False, indent=1))
