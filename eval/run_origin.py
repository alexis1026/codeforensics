"""Evaluacion del detector de origen IA: humano (stdlib) vs IA (generado).

Uso:
    python eval/run_origin.py --human eval/human --ai eval/ai --out resultados.json [--threshold 20]
"""

import argparse
import json
import sys
from pathlib import Path

from codeforensics.ai_origin import analyze_origin


def score_dir(directory: str) -> dict:
    out = {}
    for path in sorted(Path(directory).glob("*.py")):
        r = analyze_origin(path.read_text(encoding="utf-8"), path, use_git=False)
        out[path.name] = r
    return out


def auc(pos: list, neg: list) -> float:
    """Probabilidad de que un ejemplo IA tenga mas puntaje que uno humano (Mann-Whitney)."""
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def confusion(pos, neg, threshold):
    tp = sum(p >= threshold for p in pos)
    fn = len(pos) - tp
    fp = sum(n >= threshold for n in neg)
    tn = len(neg) - fp
    return {"tp": tp, "fn": fn, "fp": fp, "tn": tn,
            "accuracy": round((tp + tn) / (len(pos) + len(neg)), 3),
            "recall_ia": round(tp / len(pos), 3) if pos else None,
            "specificity_humano": round(tn / len(neg), 3) if neg else None,
            "precision_ia": round(tp / (tp + fp), 3) if (tp + fp) else None}


def best_threshold(pos, neg) -> float:
    """Umbral que maximiza la exactitud balanceada (se elige en el conjunto de desarrollo)."""
    best, best_bal = 50.0, -1.0
    for t in sorted(set(pos + neg)) + [101]:
        c = confusion(pos, neg, t)
        bal = (c["recall_ia"] + c["specificity_humano"]) / 2
        if bal > best_bal:
            best, best_bal = t, bal
    return best


def signal_rates(results: dict) -> dict:
    rates = {}
    for r in results.values():
        for s in r["signals"]:
            rates.setdefault(s["id"], 0)
            rates[s["id"]] += s["intensity"] >= 0.3
    return {k: f"{v}/{len(results)}" for k, v in rates.items()}


def evaluate(human_dirs, ai_dirs, threshold=None):
    human = {}
    ai = {}
    for d in human_dirs:
        human.update(score_dir(d))
    for d in ai_dirs:
        ai.update(score_dir(d))
    h = [r["probability"] for r in human.values()]
    a = [r["probability"] for r in ai.values()]
    t = best_threshold(a, h) if threshold is None else threshold
    return {
        "n_humano": len(h), "n_ia": len(a),
        "media_humano": round(sum(h) / len(h), 1), "media_ia": round(sum(a) / len(a), 1),
        "auc": round(auc(a, h), 3),
        "umbral_skill_50": confusion(a, h, 50),
        "umbral_usado": t, "con_umbral_usado": confusion(a, h, t),
        "senales_humano": signal_rates(human), "senales_ia": signal_rates(ai),
        "puntajes_humano": {k: v["probability"] for k, v in human.items()},
        "puntajes_ia": {k: v["probability"] for k, v in ai.items()},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--human", nargs="+", required=True)
    ap.add_argument("--ai", nargs="+", required=True)
    ap.add_argument("--threshold", type=float)
    ap.add_argument("--out")
    args = ap.parse_args()
    res = evaluate(args.human, args.ai, args.threshold)
    text = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    sys.exit(0)
