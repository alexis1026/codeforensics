"""Genera docs/index.html (pagina del articulo) a partir de los resultados reales.

Uso (desde la raiz del repositorio):
    python tools/build_site.py

Las tablas, graficos y cifras salen de eval/resultados/*.json y del catalogo de reglas,
de modo que la pagina no contiene numeros transcritos a mano.
"""

import html
import json
from pathlib import Path

from codeforensics.ai_origin import SIGNALS
from codeforensics.rules import RULES

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "eval" / "resultados"
OUT = ROOT / "docs" / "index.html"

REPO_URL = "https://github.com/alexis1026/codeforensics"
SITE_URL = "https://alexis1026.github.io/codeforensics/"

# Ejemplos disponibles en el probador web y en docs/ejemplos/ (para descargarlos sin clonar)
EXAMPLES = [
    ("examples/humano_con_errores.py", "Programa con errores (escrito a mano)"),
    ("examples/generado_ia.py", "Programa generado por IA (sin editar)"),
    ("examples/limpio.py", "Programa limpio"),
    ("eval/programs/A_inventario_con_problemas.py", "A · Inventario con SQLite (con problemas)"),
    ("eval/programs/B_backup_con_problemas.py", "B · Respaldo de archivos (con problemas)"),
    ("eval/programs/C_app_con_problemas.py", "C · Aplicación con red y base de datos (con problemas)"),
    ("eval/programs/D_estadisticas_con_problemas.py", "D · Estadísticas (con problemas)"),
]

e = html.escape
rules_res = json.loads((RES / "reglas.json").read_text(encoding="utf-8"))
v0 = json.loads((RES / "origen_v0_desarrollo.json").read_text(encoding="utf-8"))
v1d = json.loads((RES / "origen_v1_desarrollo.json").read_text(encoding="utf-8"))
v1t = json.loads((RES / "origen_v1_prueba.json").read_text(encoding="utf-8"))
adj = json.loads((RES / "adjudicacion_stdlib.json").read_text(encoding="utf-8"))
prog = rules_res["programas"]
frag = rules_res["fragmentos"]
cover = rules_res["cobertura_reglas"]

TOOLS = ("codeforensics", "ruff", "pylint", "bandit", "union_3_herramientas")
LABEL = {"codeforensics": "CodeForensics", "ruff": "ruff", "pylint": "pylint", "bandit": "bandit",
         "union_3_herramientas": "ruff + pylint + bandit"}
VAR = {"codeforensics": "--c1", "ruff": "--c2", "pylint": "--c3", "bandit": "--c4", "union_3_herramientas": "--c5"}
PRACT = {"P1": "Fiabilidad", "P2": "Seguridad", "P3": "Mantenibilidad"}


def f2(x):
    return "n/a" if x is None else f"{x:.2f}"


# ---------- tablas ----------
def rules_tables() -> str:
    out = []
    for p, name in PRACT.items():
        rows = []
        for r in sorted((x for x in RULES if x.practice == p), key=lambda x: x.rule_id):
            dag = ' <span class="dagger" title="Heurística: confianza media">†</span>' if r.heuristic else ""
            rows.append(f'<tr><td><code>{e(r.rule_id)}</code></td><td>{e(r.title)}{dag}</td>'
                        f'<td><span class="sev {e(r.severity)}">{e(r.severity)}</span></td><td>{e(r.reference)}</td></tr>')
        out.append(f'<details{" open" if p == "P2" else ""}><summary><span>{p} · {name}</span><span>14 reglas</span></summary>'
                   '<div class="tablewrap"><table><thead><tr><th>ID</th><th>Patrón detectado</th><th>Severidad</th>'
                   f'<th>Referencia</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')
    return "\n".join(out)


def signals_table() -> str:
    rows = []
    for sid, name, direction, pts in SIGNALS:
        sign = "+" if direction == "IA" else "−"
        rows.append(f'<tr><td><code>{sid}</code></td><td>{e(name)}</td><td>{"A favor de IA" if direction == "IA" else "A favor de humano"}</td>'
                    f'<td class="num">{sign}{pts}</td></tr>')
    return ('<div class="tablewrap"><table><thead><tr><th>ID</th><th>Señal</th><th>Dirección</th><th class="num">Puntos máx.</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def programs_table() -> str:
    rows = []
    for k in TOOLS:
        v = prog["global"][k]
        cls = ' class="best"' if k == "codeforensics" else ""
        rows.append(f'<tr{cls}><td>{LABEL[k]}</td><td class="num">{v["tp"]}</td><td class="num">{v["fp"]}</td><td class="num">{v["fn"]}</td>'
                    f'<td class="num">{f2(v["precision"])}</td><td class="num">{f2(v["recall"])}</td><td class="num">{f2(v["f1"])}</td></tr>')
    return ('<div class="tablewrap"><table><thead><tr><th>Herramienta</th><th class="num">VP</th><th class="num">FP</th><th class="num">FN</th>'
            '<th class="num">Precisión</th><th class="num">Exhaustividad</th><th class="num">F1</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def fragments_table() -> str:
    n = len(frag)

    def cnt(key, kind):
        return sum(bool(x[f"{key}_{kind}"]) for x in frag.values())

    union_pos = sum(any(x[f"{t}_pos"] for t in ("ruff", "pylint", "bandit")) for x in frag.values())
    union_neg = sum(any(x[f"{t}_neg"] for t in ("ruff", "pylint", "bandit")) for x in frag.values())
    data = [("CodeForensics", cnt("codeforensics", "pos"), cnt("codeforensics", "neg")), ("ruff", cnt("ruff", "pos"), cnt("ruff", "neg")),
            ("pylint", cnt("pylint", "pos"), cnt("pylint", "neg")), ("bandit", cnt("bandit", "pos"), cnt("bandit", "neg")),
            ("ruff + pylint + bandit", union_pos, union_neg)]
    rows = "".join(f'<tr><td>{a}</td><td class="num">{b} de {n}</td><td class="num">{c}</td></tr>' for a, b, c in data)
    return ('<div class="tablewrap"><table><thead><tr><th>Herramienta</th><th class="num">Detecta el caso con error</th>'
            f'<th class="num">Falsos positivos en la versión corregida</th></tr></thead><tbody>{rows}</tbody></table></div>')


def adjudication_table() -> str:
    rows = [("Correcto y accionable", adj["tp"]),
            ("Coincide con la regla, pero es un idioma deliberado (p. ej. <code>except ImportError: pass</code>)", adj["benigno"]),
            ("Error de la regla (falso positivo)", adj["fp"])]
    body = "".join(f'<tr><td>{a}</td><td class="num">{b}</td></tr>' for a, b in rows)
    return f'<div class="tablewrap"><table><thead><tr><th>Juicio manual</th><th class="num">Hallazgos (de {adj["n"]})</th></tr></thead><tbody>{body}</tbody></table></div>'


def origin_table() -> str:
    def row(label, r, key, thr, bold=False):
        c = r[key]
        cls = ' class="best"' if bold else ""
        return (f'<tr{cls}><td>{label}</td><td class="num">{r["n_humano"]} / {r["n_ia"]}</td><td class="num">{r["auc"]:.2f}</td>'
                f'<td class="num">{thr}</td><td class="num">{c["recall_ia"]:.2f}</td><td class="num">{c["specificity_humano"]:.2f}</td>'
                f'<td class="num">{c["accuracy"]:.2f}</td></tr>')

    rows = [row("v0 · desarrollo (antes de corregir)", v0, "umbral_skill_50", "50"),
            row("v0 · desarrollo", v0, "con_umbral_usado", f'{v0["umbral_usado"]:g}'),
            row("v1 · desarrollo", v1d, "con_umbral_usado", f'{v1d["umbral_usado"]:g}'),
            row("v1 · <b>prueba reservada</b>", v1t, "con_umbral_usado", f'{v1t["umbral_usado"]:g}', True),
            row("v1 · prueba reservada, umbral 50", v1t, "umbral_skill_50", "50")]
    return ('<div class="tablewrap"><table><thead><tr><th>Conjunto</th><th class="num">Humano / IA</th><th class="num">AUC</th>'
            '<th class="num">Umbral (%)</th><th class="num">Recall IA</th><th class="num">Especificidad</th><th class="num">Exactitud</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


# ---------- graficos SVG ----------
def f1_chart() -> str:
    W, H, L, R, T, B = 880, 340, 46, 10, 20, 58
    groups = [("P1", "P1 · Fiabilidad"), ("P2", "P2 · Seguridad"), ("P3", "P3 · Mantenibilidad"), ("G", "Global")]
    gw = (W - L - R) / len(groups)
    bw, gap = 30, 4
    inner = len(TOOLS) * bw + (len(TOOLS) - 1) * gap
    ph = H - T - B
    parts = [f'<svg class="fig" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t1 d1"><title id="t1">F1 por práctica y herramienta</title>'
             '<desc id="d1">Barras agrupadas con el F1 de CodeForensics, ruff, pylint, bandit y la unión de las tres, en las tres prácticas y en total.</desc>']
    for v in (0, .25, .5, .75, 1):
        y = T + ph * (1 - v)
        parts.append(f'<line class="grid" x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}"/><text class="muted" x="{L - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end">{v:.2f}</text>')
    for gi, (key, name) in enumerate(groups):
        gx = L + gi * gw + (gw - inner) / 2
        for ti, tool in enumerate(TOOLS):
            src = prog["global"][tool] if key == "G" else prog["por_practica"][key][tool]
            v = src["f1"]
            x = gx + ti * (bw + gap)
            if v is None:
                parts.append(f'<text class="muted" x="{x + bw / 2:.1f}" y="{T + ph - 6}" font-size="10" text-anchor="middle">n/a</text>')
                continue
            h = ph * v
            parts.append(f'<rect x="{x:.1f}" y="{T + ph - h:.1f}" width="{bw}" height="{h:.1f}" rx="3" style="fill:var({VAR[tool]})"/>'
                         f'<text x="{x + bw / 2:.1f}" y="{T + ph - h - 5:.1f}" font-size="11" text-anchor="middle">{v:.2f}</text>')
        parts.append(f'<text x="{L + gi * gw + gw / 2:.1f}" y="{H - 30}" font-size="13" font-weight="600" text-anchor="middle">{name}</text>')
    parts.append(f'<line class="axis" x1="{L}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}"/></svg>')
    legend = '<div class="legend">' + "".join(f'<span><i style="background:var({VAR[t]})"></i>{LABEL[t]}</span>' for t in TOOLS) + "</div>"
    return legend + "".join(parts)


def dot_plot() -> str:
    W, H = 880, 330
    x0, x1 = 150, 850

    def sx(v):
        return x0 + (x1 - x0) * v / 50

    parts = [f'<svg class="fig" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t2 d2"><title id="t2">Probabilidad de IA estimada por archivo</title>'
             '<desc id="d2">Puntos por archivo en dos paneles (desarrollo y prueba reservada). Los círculos son código humano y los cuadrados son código generado por IA. '
             'Se marcan el umbral ajustado y el umbral de 50 por ciento.</desc>']
    panels = [("Desarrollo (v1)", v1d, 20), ("Prueba reservada (v1)", v1t, 190)]
    for title, res, top in panels:
        parts.append(f'<text x="{x0}" y="{top}" font-size="13" font-weight="600">{title}</text>')
        rows = [("Humano", res["puntajes_humano"], top + 38, "c"), ("IA", res["puntajes_ia"], top + 92, "s")]
        for label, scores, cy, shape in rows:
            parts.append(f'<text x="{x0 - 12}" y="{cy + 4}" font-size="12" text-anchor="end">{label}</text>'
                         f'<line class="axis" x1="{x0}" x2="{x1}" y1="{cy}" y2="{cy}"/>')
            vals = sorted(scores.values())
            offs = [-16, 0, 16]
            for i, v in enumerate(vals):
                y = cy + offs[i % 3]
                if shape == "c":
                    parts.append(f'<circle cx="{sx(v):.1f}" cy="{y}" r="5.5" fill="none" stroke="var(--c1)" stroke-width="2"/>')
                else:
                    parts.append(f'<rect x="{sx(v) - 5.5:.1f}" y="{y - 5.5}" width="11" height="11" fill="var(--c2)"/>')
        thr = res["umbral_usado"]
        parts.append(f'<line x1="{sx(thr):.1f}" x2="{sx(thr):.1f}" y1="{top + 8}" y2="{top + 112}" stroke="var(--muted)" stroke-dasharray="4 4"/>'
                     f'<text class="muted" x="{sx(thr) + 4:.1f}" y="{top + 18}" font-size="11">umbral ajustado ({thr:g})</text>'
                     f'<line x1="{sx(50):.1f}" x2="{sx(50):.1f}" y1="{top + 8}" y2="{top + 112}" stroke="var(--bad)" stroke-width="1.5"/>'
                     f'<text x="{sx(50) - 4:.1f}" y="{top + 18}" font-size="11" text-anchor="end" style="fill:var(--bad)">umbral de la skill (50)</text>')
    for v in range(0, 51, 10):
        parts.append(f'<text class="muted" x="{sx(v):.1f}" y="{H - 8}" font-size="11" text-anchor="middle">{v}</text>')
    parts.append(f'<text class="muted" x="{(x0 + x1) / 2:.0f}" y="{H - 4}" font-size="11" text-anchor="middle">Probabilidad de IA estimada (%)</text></svg>')
    legend = ('<div class="legend"><span><svg width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="none" stroke="var(--c1)" stroke-width="2"/></svg> Código humano</span>'
              '<span><svg width="14" height="14" aria-hidden="true"><rect x="2" y="2" width="10" height="10" fill="var(--c2)"/></svg> Código generado por IA</span></div>')
    return legend + "".join(parts)


ARCH_SVG = '''<svg class="fig" viewBox="0 0 900 380" role="img" aria-labelledby="t3 d3">
<title id="t3">Arquitectura de CodeForensics</title>
<desc id="d3">Un archivo Python entra al cargador, que construye el árbol sintáctico. De ahí salen dos módulos: reglas de fiabilidad, seguridad y mantenibilidad, y señales de origen por IA. Ambos producen hallazgos con un formato único, que alimentan la puntuación y el reporte. Una capa con modelo de lenguaje aparece punteada como trabajo futuro.</desc>
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" style="fill:var(--muted)"/></marker></defs>
<rect class="box" x="10" y="150" width="130" height="70" rx="12"/><text x="75" y="182" font-size="14" font-weight="600" text-anchor="middle">archivo.py</text><text class="muted" x="75" y="201" font-size="12" text-anchor="middle">código fuente</text>
<rect class="box" x="190" y="150" width="140" height="70" rx="12"/><text x="260" y="180" font-size="14" font-weight="600" text-anchor="middle">Cargador</text><text class="muted" x="260" y="199" font-size="12" text-anchor="middle">árbol sintáctico (AST)</text>
<rect class="box accent" x="390" y="40" width="210" height="110" rx="12"/><text x="495" y="66" font-size="14" font-weight="600" text-anchor="middle">Reglas deterministas</text>
<text class="muted" x="495" y="88" font-size="12" text-anchor="middle">P1 Fiabilidad · 14</text><text class="muted" x="495" y="106" font-size="12" text-anchor="middle">P2 Seguridad · 14</text><text class="muted" x="495" y="124" font-size="12" text-anchor="middle">P3 Mantenibilidad · 14</text>
<rect class="box accent" x="390" y="200" width="210" height="80" rx="12"/><text x="495" y="228" font-size="14" font-weight="600" text-anchor="middle">Origen por IA</text><text class="muted" x="495" y="248" font-size="12" text-anchor="middle">18 señales · opcional PyPI</text><text class="muted" x="495" y="264" font-size="12" text-anchor="middle">resultado: indicio, no veredicto</text>
<rect class="box dash" x="390" y="305" width="210" height="58" rx="12"/><text x="495" y="331" font-size="13" text-anchor="middle">Capa con LLM</text><text class="muted" x="495" y="349" font-size="12" text-anchor="middle">trabajo futuro (--llm)</text>
<rect class="box" x="650" y="130" width="120" height="110" rx="12"/><text x="710" y="165" font-size="14" font-weight="600" text-anchor="middle">Hallazgos</text><text class="muted" x="710" y="185" font-size="12" text-anchor="middle">formato único:</text><text class="muted" x="710" y="201" font-size="12" text-anchor="middle">regla, línea,</text><text class="muted" x="710" y="217" font-size="12" text-anchor="middle">severidad, ref.</text>
<rect class="box" x="800" y="60" width="92" height="64" rx="12"/><text x="846" y="90" font-size="13" font-weight="600" text-anchor="middle">Puntaje</text><text class="muted" x="846" y="108" font-size="11" text-anchor="middle">0-100 · 0-10</text>
<rect class="box" x="800" y="240" width="92" height="64" rx="12"/><text x="846" y="270" font-size="13" font-weight="600" text-anchor="middle">Reporte</text><text class="muted" x="846" y="288" font-size="11" text-anchor="middle">MD · JSON</text>
<path class="arrow" d="M140 185H188" marker-end="url(#ah)"/><path class="arrow" d="M330 185C360 185 360 95 388 95" marker-end="url(#ah)"/><path class="arrow" d="M330 185C360 185 360 240 388 240" marker-end="url(#ah)"/>
<path class="arrow" d="M600 95C625 95 625 160 648 160" marker-end="url(#ah)"/><path class="arrow" d="M600 240C625 240 625 205 648 205" marker-end="url(#ah)"/>
<path class="arrow" d="M770 160C785 160 785 100 798 100" marker-end="url(#ah)"/><path class="arrow" d="M770 210C785 210 785 270 798 270" marker-end="url(#ah)"/>
<path class="arrow" d="M600 334C640 334 640 250 648 235" stroke-dasharray="5 5" marker-end="url(#ah)"/>
</svg>'''

TEMPLATE = (ROOT / "tools" / "plantilla.html").read_text(encoding="utf-8")


def stat(value, label):
    return f'<div class="stat"><b>{value}</b><span>{label}</span></div>'


def build_probador() -> int:
    """Empaqueta el paquete Python y los ejemplos para el probador web (Pyodide).

    El probador ejecuta exactamente este código, de modo que el navegador y la CLI dan el mismo resultado.
    """
    from codeforensics import __version__

    pkg_dir = ROOT / "src" / "codeforensics"
    files = {f"codeforensics/{p.relative_to(pkg_dir).as_posix()}": p.read_text(encoding="utf-8")
             for p in sorted(pkg_dir.rglob("*.py")) if "__pycache__" not in p.parts}
    ej_dir = OUT.parent / "ejemplos"
    ej_dir.mkdir(exist_ok=True)
    examples = []
    for rel, title in EXAMPLES:
        src = ROOT / rel
        code = src.read_text(encoding="utf-8")
        (ej_dir / src.name).write_text(code, encoding="utf-8")
        examples.append({"archivo": src.name, "titulo": title, "codigo": code})
    out_dir = OUT.parent / "probador"
    out_dir.mkdir(exist_ok=True)
    data = {"version": __version__, "files": files, "examples": examples}
    (out_dir / "paquete.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return len(files)


def anatomy() -> str:
    """Anatomía de un hallazgo real (no ilustrativo) del ejemplo con errores."""
    from codeforensics.analyzer import analyze_file

    rel = "examples/humano_con_errores.py"
    findings = analyze_file(ROOT / rel)
    f = next((x for x in findings if x.rule_id == "2.03"), findings[0])
    rows = [("Ubicación", f'<code>{e(rel)}:{f.line}</code>', "dónde mirar"),
            ("Problema", e(f.message), "qué regla se cumple y por qué"),
            ("Evidencia", f'<code>{e(f.evidence)}</code>', "la línea literal del código"),
            ("Severidad", f'<span class="sev {e(f.severity)}">{e(f.severity)}</span>', "cuánto daño haría"),
            ("Confianza", e(f.confidence), "cuánto creer el hallazgo (Media = heurística)"),
            ("Referencia", e(f.reference), "norma o herramienta que lo respalda")]
    body = "".join(f'<dt>{a}</dt><dd>{b}</dd><dd class="why">{c}</dd>' for a, b, c in rows)
    return (f'<div class="anatomy"><div class="an-head"><code>{e(f.rule_id)}</code><b>{e(f.title)}</b>'
            f'<span>{e(f.practice)} · {PRACT[f.practice]}</span></div><dl>{body}</dl></div>')


def main():
    n_files = build_probador()
    sample = (ROOT / "examples" / "reportes" / "humano_con_errores.md").read_text(encoding="utf-8").splitlines()
    excerpt = "\n".join(sample[7:25])
    union = prog["global"]["union_3_herramientas"]
    cf = prog["global"]["codeforensics"]
    tokens = {
        "RULES_TABLES": rules_tables(),
        "SIGNALS_TABLE": signals_table(),
        "PROGRAMS_TABLE": programs_table(),
        "FRAGMENTS_TABLE": fragments_table(),
        "ADJ_TABLE": adjudication_table(),
        "ORIGIN_TABLE": origin_table(),
        "F1_CHART": f1_chart(),
        "DOT_PLOT": dot_plot(),
        "ARCH_SVG": ARCH_SVG,
        "ANATOMY": anatomy(),
        "EJEMPLOS_LINKS": ", ".join(f'<a href="ejemplos/{e(Path(r).name)}" download><code>{e(Path(r).name)}</code></a>' for r, _ in EXAMPLES),
        "REPO_URL": REPO_URL,
        "SITE_URL": SITE_URL,
        "EXCERPT": e(excerpt),
        "N_ETIQUETAS": str(rules_res["programas"]["etiquetas_totales"]),
        "N_ARCHIVOS": str(rules_res["programas"]["archivos"]),
        "UNION_RECALL": f2(union["recall"]),
        "UNION_F1": f2(union["f1"]),
        "CF_F1": f2(cf["f1"]),
        "ADJ_N": str(adj["n"]),
        "ADJ_DEF": f'{adj["precision_por_definicion"] * 100:.0f}',
        "ADJ_ACC": f'{adj["precision_accionable"] * 100:.0f}',
        "ADJ_FP": str(adj["fp"]),
        "ADJ_IC_DEF": f'{adj["ic95_definicion"][0] * 100:.0f}-{adj["ic95_definicion"][1] * 100:.0f}',
        "ADJ_IC_ACC": f'{adj["ic95_accionable"][0] * 100:.0f}-{adj["ic95_accionable"][1] * 100:.0f}',
        "AUC_DEV": f'{v1d["auc"]:.2f}',
        "AUC_TEST": f'{v1t["auc"]:.2f}',
        "AUC_V0": f'{v0["auc"]:.2f}',
        "N_HUM_TEST": str(v1t["n_humano"]),
        "N_IA_TEST": str(v1t["n_ia"]),
        "N_TEST": str(v1t["n_humano"] + v1t["n_ia"]),
        "N_HUM_DEV": str(v1d["n_humano"]),
        "N_IA_DEV": str(v1d["n_ia"]),
        "COVER": str(cover["con_equivalente_en_alguna_herramienta"]),
        "STATS": "".join([stat("42", "reglas en 3 prácticas"), stat(f2(cf["recall"]), "exhaustividad en los 8 programas"),
                          stat(f'{adj["precision_por_definicion"] * 100:.0f} %', "coincide con la regla (código humano real)"),
                          stat(f'{v1t["auc"]:.2f}', "AUC del origen IA en la prueba reservada")]),
    }
    page = TEMPLATE
    for key, value in tokens.items():
        page = page.replace(f"@@{key}@@", value)
    missing = [w for w in page.split("@@") if w.isupper() and "_" in w]
    if missing:
        raise SystemExit(f"Tokens sin reemplazar: {missing[:5]}")
    OUT.write_text(page, encoding="utf-8")
    (OUT.parent / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Generado {OUT} ({len(page) // 1024} KB); probador con {n_files} módulos y {len(EXAMPLES)} ejemplos")


if __name__ == "__main__":
    main()
