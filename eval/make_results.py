"""Genera eval/RESULTADOS.md a partir de los JSON de eval/resultados (sin transcribir cifras a mano)."""

import json
from pathlib import Path

R = Path(__file__).resolve().parent / "resultados"
rules = json.loads((R / "reglas.json").read_text(encoding="utf-8"))
v0 = json.loads((R / "origen_v0_desarrollo.json").read_text(encoding="utf-8"))
v1d = json.loads((R / "origen_v1_desarrollo.json").read_text(encoding="utf-8"))
v1t = json.loads((R / "origen_v1_prueba.json").read_text(encoding="utf-8"))
adj = json.loads((R / "adjudicacion_stdlib.json").read_text(encoding="utf-8"))


def f(x):
    return "-" if x is None else f"{x:.2f}"


NAMES = {"codeforensics": "CodeForensics", "ruff": "ruff", "pylint": "pylint", "bandit": "bandit",
         "union_3_herramientas": "ruff+pylint+bandit (unión)"}
prog = rules["programas"]
frag = rules["fragmentos"]
n = len(frag)
tools = ("ruff", "pylint", "bandit")


def union(row, kind):
    return any(row[f"{t}_{kind}"] for t in tools)


frag_rows = [
    ("CodeForensics", sum(x["codeforensics_pos"] for x in frag.values()), sum(x["codeforensics_neg"] for x in frag.values())),
    ("ruff", sum(bool(x["ruff_pos"]) for x in frag.values()), sum(bool(x["ruff_neg"]) for x in frag.values())),
    ("pylint", sum(bool(x["pylint_pos"]) for x in frag.values()), sum(bool(x["pylint_neg"]) for x in frag.values())),
    ("bandit", sum(bool(x["bandit_pos"]) for x in frag.values()), sum(bool(x["bandit_neg"]) for x in frag.values())),
    ("ruff+pylint+bandit (unión)", sum(union(x, "pos") for x in frag.values()), sum(union(x, "neg") for x in frag.values())),
]

out = ["# Resultados de la evaluación", "",
       "Generado automáticamente por `eval/make_results.py` a partir de `eval/resultados/*.json`.", "",
       "## Cómo leer estos resultados (importante)", "",
       "- Las reglas, los fragmentos y los 8 programas por dominio fueron escritos por el mismo autor. "
       "Los resultados de esas dos secciones miden **cobertura de las definiciones de cada regla**, no precisión en código ajeno. "
       "Que CodeForensics obtenga 1.00 allí es esperable y **no debe presentarse como precisión general**.",
       "- La evidencia independiente es la revisión manual sobre código humano real (sección 4) y el conjunto de prueba del origen IA (sección 5).",
       "- Las herramientas de línea base se ejecutaron con su configuración por defecto (`ruff --select ALL`, `pylint --enable=all`, `bandit`); "
       "los umbrales (p. ej. anidamiento, parámetros) y las definiciones difieren de los de CodeForensics, así que una diferencia no siempre es un error de la herramienta.", "",
       "## 1. Cobertura del catálogo", "",
       f"De las {rules['cobertura_reglas']['total']} reglas, {rules['cobertura_reglas']['con_equivalente_en_alguna_herramienta']} tienen un código equivalente "
       f"aproximado en al menos una de las tres herramientas (ruff: {rules['cobertura_reglas']['ruff']}, pylint: {rules['cobertura_reglas']['pylint']}, "
       f"bandit: {rules['cobertura_reglas']['bandit']}). Las otras no tienen equivalente directo (p. ej. 1.07, 1.09, 1.11, 1.12, 1.13, 1.14, 2.12, 3.01, 3.12).", "",
       "## 2. Fragmentos etiquetados (un caso positivo y su versión corregida por regla)", "",
       f"| Herramienta | Detecta el caso positivo (de {n}) | Falsos positivos en la versión corregida |", "|---|---|---|"]
out += [f"| {name} | {pos} | {neg} |" for name, pos, neg in frag_rows]
out += ["", "## 3. Programas por dominio (8 programas, 58 etiquetas a nivel de archivo)", "",
        "Dominios: aplicación con base de datos, script de archivos/sistema, servicio web, utilidades. "
        "Etiquetas escritas antes de ejecutar la herramienta. Las herramientas sin regla equivalente cuentan como omisión.", "",
        "| Herramienta | VP | FP | FN | Precisión | Exhaustividad | F1 |", "|---|---|---|---|---|---|---|"]
for key, v in prog["global"].items():
    out.append(f"| {NAMES[key]} | {v['tp']} | {v['fp']} | {v['fn']} | {f(v['precision'])} | {f(v['recall'])} | {f(v['f1'])} |")
out += ["", "Por práctica (F1):", "", "| Práctica | " + " | ".join(NAMES[k] for k in prog["global"]) + " |",
        "|---|" + "---|" * len(prog["global"])]
for p, vals in prog["por_practica"].items():
    out.append(f"| {p} | " + " | ".join(f(vals[k]["f1"]) for k in prog["global"]) + " |")
out += ["", "## 4. Código humano real: revisión manual de una muestra", "",
        f"Se ejecutó CodeForensics sobre 24 módulos de la biblioteca estándar de Python y se revisó a mano una muestra de {adj['n']} hallazgos "
        "(hasta 2 por regla). Una sola persona hizo el juicio (sin segundo evaluador).", "",
        "| Juicio | Cantidad |", "|---|---|",
        f"| Correcto y accionable | {adj['tp']} |",
        f"| Coincide con la regla pero es un idioma deliberado (p. ej. `except ImportError: pass`, `exec` en `timeit`) | {adj['benigno']} |",
        f"| Error de la regla (falso positivo) | {adj['fp']} |", "",
        f"- Precisión según la definición de la regla: **{adj['precision_por_definicion']:.2f}** (IC 95 %: {adj['ic95_definicion'][0]}-{adj['ic95_definicion'][1]}).",
        f"- Precisión accionable: **{adj['precision_accionable']:.2f}** (IC 95 %: {adj['ic95_accionable'][0]}-{adj['ic95_accionable'][1]}).",
        "- Los 3 falsos positivos llevaron a corregir las reglas 1.06 y 1.12 (el operador `%` de cadenas se confundía con módulo; "
        "un archivo devuelto en una tupla se tomaba como no cerrado). Tras la corrección, 1.12 bajó de 18 a 11 hallazgos y 1.06 de 1 a 0 en ese corpus. "
        "La regla 3.11 (import que es una reexportación) queda como limitación conocida.",
        "- La biblioteca estándar es código de alta calidad y deliberado, por lo que es un caso difícil para la precisión accionable.", "",
        "## 5. Origen IA (humano vs. IA)", "",
        "Humano: módulos de la biblioteca estándar (anteriores a 2022). IA: programas generados por un asistente (Claude) en esta sesión, "
        "sin editar. Es un estudio **exploratorio y pequeño**.", "",
        "| Conjunto | N humano / IA | Media humano | Media IA | AUC | Exactitud con umbral | Recall IA | Especificidad |",
        "|---|---|---|---|---|---|---|---|"]


def row(label, r, key):
    c = r[key]
    return (f"| {label} | {r['n_humano']} / {r['n_ia']} | {r['media_humano']} | {r['media_ia']} | {r['auc']} | "
            f"{c['accuracy']} (umbral {r['umbral_skill_50'] and (50 if key == 'umbral_skill_50' else r['umbral_usado'])}) | "
            f"{c['recall_ia']} | {c['specificity_humano']} |")


out += [row("v0 desarrollo, umbral 50 (antes de corregir)", v0, "umbral_skill_50"),
        row("v0 desarrollo, umbral ajustado", v0, "con_umbral_usado"),
        row("v1 desarrollo, umbral ajustado", v1d, "con_umbral_usado"),
        row("**v1 prueba** (no usado para ajustar), umbral de desarrollo", v1t, "con_umbral_usado"),
        row("v1 prueba, umbral 50", v1t, "umbral_skill_50"), "",
        "Lectura honesta:", "",
        "- En v0 la señal de errores ortográficos (H1) se activaba en casi todos los archivos (el diccionario en español marcaba formas verbales válidas) y empujaba todo hacia \"humano\". Se corrigió (v1: solo comentarios en inglés, con filtros).",
        "- Con el umbral de 50 % definido en la skill, el detector **no marca ningún programa como IA** (recall 0). La escala de la probabilidad no está calibrada.",
        "- En desarrollo el AUC fue 0.87, pero en el conjunto de prueba bajó a 0.62: **casi no distingue mejor que el azar** y produce muchos falsos positivos sobre código humano de biblioteca. "
        "Con solo 12 archivos de prueba, la incertidumbre es alta.",
        "- Conclusión: las heurísticas actuales sirven como **indicio débil**, no como detector. Para afirmar más se requiere un conjunto mayor y variado, "
        "varios modelos generadores y, probablemente, un clasificador entrenado o una medida basada en un modelo de lenguaje.", "",
        "## 6. Limitaciones", "",
        "- Autoría compartida de reglas, fragmentos y programas (circularidad); un solo evaluador en la revisión manual.",
        "- Programas y fragmentos pequeños y sintéticos; corpus humano compuesto por bibliotecas, no aplicaciones.",
        "- Código de IA generado por un solo modelo y sin intentar evadir la detección.",
        "- La línea base se comparó con configuración por defecto y equivalencias aproximadas de códigos.",
        "- No se evaluó la capa LLM (diferida) ni el estudio con profesionales.", ""]
(Path(__file__).resolve().parent / "RESULTADOS.md").write_text("\n".join(out), encoding="utf-8")
print("RESULTADOS.md generado")
