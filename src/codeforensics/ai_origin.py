"""Indicios de que un codigo Python fue generado con IA.

Resultado orientativo: es una estimacion probabilistica, no un veredicto.
Usa solo la biblioteca estandar; black y pyspellchecker son opcionales y
la consulta a PyPI solo se hace con online=True.
"""

from __future__ import annotations

import ast
import difflib
import importlib.util
import io
import re
import statistics
import subprocess
import sys
import tokenize
from dataclasses import asdict, dataclass, field
from pathlib import Path

try:  # opcionales
    import black as _black
except Exception:  # pragma: no cover
    _black = None
try:
    from spellchecker import SpellChecker as _SpellChecker
except Exception:  # pragma: no cover
    _SpellChecker = None

from .models import Config
from .rules import Context
from .rules.p3_maintainability import commented_code

# (id, nombre, direccion, puntos maximos)
SIGNALS = [
    ("S1", "Comentarios que repiten el código", "IA", 12),
    ("S2", "Docstrings uniformes y completos", "IA", 10),
    ("S3", "Nombres genéricos de manual", "IA", 8),
    ("S4", "Defensividad excesiva", "IA", 8),
    ("S5", "Formato impecable (black)", "IA", 6),
    ("S6", "Estructura de tutorial", "IA", 8),
    ("S7", "Frases típicas de asistentes", "IA", 10),
    ("S8", "Funcionalidad extra no solicitada", "IA", 6),
    ("S9", "Dependencias inexistentes o APIs obsoletas", "IA", 14),
    ("S10", "Valores de ejemplo genéricos", "IA", 6),
    ("S11", "Historial git de un solo commit", "IA", 6),
    ("S12", "Ausencia total de señales humanas", "IA", 6),
    ("H1", "Errores ortográficos en comentarios", "Humano", 10),
    ("H2", "Estilos mezclados", "Humano", 8),
    ("H3", "Restos de depuración o código comentado", "Humano", 8),
    ("H4", "Contexto real (tickets, fechas, TODO/FIXME)", "Humano", 10),
    ("H5", "Errores de lógica típicos de una persona", "Humano", 5),
    ("H6", "Historial git con evolución gradual", "Humano", 8),
]
META = {s[0]: s for s in SIGNALS}

GENERIC_FUNC = re.compile(
    r"^(process|handle|manage|perform|execute|run)_[a-z_]+$|^(helper|util|utils|utility)(_.*)?$|"
    r"^(get|fetch|load)_data$|^(validate|check)_input$"
)
GENERIC_VARS = {"result", "results", "data", "item", "items", "value", "values", "response",
                "output", "temp", "records", "entry", "entries"}
PHRASES = [
    r"\bhere'?s\b", r"\bnote:", r"\bthis (function|method|class|script|module|program) "
    r"(is|will|takes|returns|calculates|handles|provides|defines|demonstrates)",
    r"\bhelper function\b", r"\bstep \d\b", r"\blet'?s\b", r"\bin this example\b",
    r"\bexample usage\b", r"\bfor demonstration\b", r"\bas an ai\b", r"\bi hope this\b",
    r"\b(esta|este) (función|método|clase|script|módulo|programa) "
    r"(es|se encarga|toma|devuelve|calcula|maneja|permite|define|demuestra)",
    r"\bejemplo de uso\b", r"\bpaso \d\b", r"\bpara demostración\b",
    r"[\U0001F300-\U0001FAFF☀-➿]",
]
EXAMPLE_VALUES = re.compile(
    r"john doe|jane doe|jane smith|john smith|example\.com|your[_ -]?(api[_ -]?)?key|"
    r"your[_ -]?(password|token|name|email|username)|lorem ipsum|foo@bar|test@test|"
    r"placeholder|path/to/|<your|todo: implement|sample[_ ]?(data|user)|"
    r"\b(alice|bob|charlie)\b|usuario@ejemplo|ejemplo@|juan p[eé]rez|mar[ií]a garc[ií]a",
    re.I,
)
DEPRECATED = {
    "datetime.datetime.utcnow", "datetime.utcnow", "datetime.datetime.utcfromtimestamp",
    "datetime.utcfromtimestamp", "time.clock", "collections.Mapping", "collections.MutableMapping",
    "collections.Iterable", "collections.Callable", "collections.Sequence", "inspect.getargspec",
    "asyncio.coroutine", "logging.warn", "os.getcwdu", "string.letters", "string.maketrans",
    "platform.linux_distribution", "base64.encodestring", "base64.decodestring", "cgi.escape",
    "unittest.makeSuite", "ast.Num", "ast.Str", "self.assertEquals", "self.assertNotEquals",
    "self.assertRegexpMatches", "self.assertItemsEqual",
}
REMOVED_MODULES = {"imp", "distutils", "asyncore", "asynchat", "smtpd", "telnetlib", "pipes"}
ALIASES = {
    "cv2": "opencv-python", "PIL": "Pillow", "yaml": "PyYAML", "sklearn": "scikit-learn",
    "bs4": "beautifulsoup4", "dateutil": "python-dateutil", "dotenv": "python-dotenv",
    "jwt": "PyJWT", "serial": "pyserial", "Crypto": "pycryptodome", "skimage": "scikit-image",
    "MySQLdb": "mysqlclient", "git": "GitPython", "attr": "attrs", "OpenSSL": "pyOpenSSL",
    "docx": "python-docx", "pptx": "python-pptx", "fitz": "PyMuPDF", "zmq": "pyzmq",
    "psycopg2": "psycopg2-binary", "flask_cors": "Flask-Cors", "flask_sqlalchemy": "Flask-SQLAlchemy",
}
ES_WORDS = {"el", "la", "de", "que", "para", "con", "los", "las", "un", "una", "se", "por", "en", "del"}
EN_WORDS = {"the", "and", "is", "to", "of", "for", "with", "this", "that", "in", "it", "are"}


@dataclass
class Signal:
    id: str
    name: str
    direction: str
    max_points: int
    intensity: float = 0.0
    points: float = 0.0
    evaluated: bool = True
    evidence: list = field(default_factory=list)

    def set(self, intensity: float, evidence=None):
        self.intensity = max(0.0, min(1.0, intensity))
        sign = 1 if self.direction == "IA" else -1
        self.points = round(sign * self.max_points * self.intensity, 1)
        self.evidence = [e for e in (evidence or []) if e][:3]


def _words(text: str) -> list[str]:
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return [w for w in re.split(r"[^A-Za-zÁÉÍÓÚáéíóúñÑ0-9]+", text.lower()) if w]


def strings_all(tree) -> list:
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _comments(source: str):
    """Lista (linea, texto, codigo_asociado)."""
    out = []
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return out
    lines = source.splitlines()
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        line_no = tok.start[0]
        before = lines[line_no - 1][: tok.start[1]].strip()
        code = before
        if not code:
            for nxt in lines[line_no:]:
                stripped = nxt.strip()
                if stripped and not stripped.startswith("#"):
                    code = stripped
                    break
        out.append((line_no, tok.string.lstrip("#").strip(), code))
    return out


def pypi_exists(dist: str, timeout: float = 5.0):
    """True/False si PyPI responde; None si no se pudo verificar."""
    import urllib.error
    import urllib.request

    req = urllib.request.Request(f"https://pypi.org/pypi/{dist}/json",
                                 headers={"User-Agent": "codeforensics/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except urllib.error.HTTPError as exc:
        return False if exc.code == 404 else None
    except Exception:
        return None


def _git_commits(path: Path):
    try:
        out = subprocess.run(
            ["git", "log", "--follow", "--pretty=%H", "--", path.name],
            cwd=path.parent, capture_output=True, text=True, timeout=10,
        )
        if out.returncode != 0:
            return None
        return len([x for x in out.stdout.split() if x])
    except Exception:
        return None


def analyze_origin(source: str, path: str | Path | None = None, online: bool = False,
                   use_git: bool = True, config: Config | None = None) -> dict:
    config = config or Config()
    signals = {sid: Signal(sid, name, direction, pts) for sid, name, direction, pts in SIGNALS}
    lines = source.splitlines()
    code_lines = sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("#"))
    comments = _comments(source)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        tree = None

    funcs, doc_texts = [], []
    if tree is not None:
        funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                d = ast.get_docstring(n)
                if d:
                    doc_texts.append(d)
    prose = " ".join([c[1] for c in comments] + doc_texts)

    # S1 comentarios redundantes
    real = [c for c in comments if len(c[1]) > 3 and not c[1].lower().startswith(("noqa", "type:", "todo", "fixme", "pylint"))]
    redundant = []
    for line_no, text, code in real:
        cw, kw = set(_words(text)), set(_words(code))
        if len(cw) < 2 or not kw:
            continue
        overlap = len(cw & kw) / len(cw)
        ratio = difflib.SequenceMatcher(None, " ".join(_words(text)), " ".join(_words(code))).ratio()
        if overlap >= 0.6 or ratio >= 0.6:
            redundant.append(f"L{line_no}: # {text}  →  {code[:50]}")
    if len(real) >= 3 and len(redundant) >= 2:
        signals["S1"].set((len(redundant) / len(real)) / 0.4, redundant)

    # S2 docstrings uniformes
    if len(funcs) >= 3:
        documented = [f for f in funcs if ast.get_docstring(f)]
        coverage = len(documented) / len(funcs)
        with_sections = sum(bool(re.search(r"^\s*(Args|Arguments|Parameters|Returns|Raises|Par[aá]metros|Retorna|Devuelve)\s*:",
                                           ast.get_docstring(f) or "", re.M | re.I)) for f in documented)
        share = with_sections / len(documented) if documented else 0
        intensity = 0.5 * max(0, min(1, (coverage - 0.5) / 0.5)) + 0.5 * min(1, share / 0.6)
        if intensity > 0:
            signals["S2"].set(intensity, [f"{len(documented)}/{len(funcs)} funciones con docstring; "
                                          f"{with_sections} con secciones Args/Returns"])

    # S3 nombres genericos
    if funcs:
        generic = [f.name for f in funcs if GENERIC_FUNC.match(f.name)]
        gvars = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
                 and n.id in GENERIC_VARS}
        intensity = (len(generic) / len(funcs)) / 0.5 + (0.3 if len(gvars) >= 3 else 0)
        if generic or len(gvars) >= 3:
            signals["S3"].set(intensity, [f"funciones: {', '.join(generic[:4])}" if generic else "",
                                          f"variables: {', '.join(sorted(gvars)[:5])}" if gvars else ""])

    # S4 defensividad
    if len(funcs) >= 3:
        count = 0
        for n in ast.walk(tree):
            if isinstance(n, ast.Try):
                count += 1
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "isinstance":
                count += 1
            elif isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and isinstance(n.exc.func, ast.Name) \
                    and n.exc.func.id in {"ValueError", "TypeError"}:
                count += 1
        avg = count / len(funcs)
        if avg >= 0.5:
            signals["S4"].set(avg / 2, [f"{count} comprobaciones defensivas en {len(funcs)} funciones"])

    # S5 formato impecable
    if code_lines >= 30:
        if _black is not None:
            try:
                same = _black.format_str(source, mode=_black.Mode()) == source
            except Exception:
                same = False
            if same:
                signals["S5"].set(0.7, ["El archivo ya coincide exactamente con el formato de black"])
        else:
            lengths = [len(ln) for ln in lines if ln.strip()]
            clean = not any(ln != ln.rstrip() for ln in lines) and "\t" not in source
            if clean and statistics.pstdev(lengths) < 18:
                signals["S5"].set(0.3, ["Sin espacios sobrantes ni tabuladores (black no disponible)"])
                signals["S5"].evidence.append("black no instalado: estimación débil")

    # S6 estructura de tutorial
    if tree is not None:
        has_main = any(f.name == "main" for f in funcs)
        has_guard = "__name__" in source and "__main__" in source
        has_example = bool(re.search(r"\b(ejemplo|example|demo|usage|uso)\b", prose, re.I))
        score = has_main + has_guard + has_example
        if score >= 2:
            signals["S6"].set(score / 3, [f"main(): {has_main}; guardia __main__: {has_guard}; menciona ejemplo/uso: {has_example}"])

    # S7 frases tipicas
    hits = [m.group(0) for p in PHRASES for m in re.finditer(p, prose, re.I)]
    if hits:
        signals["S7"].set(len(hits) / 4, [", ".join(hits[:4])])

    # S8 funcionalidad extra
    if tree is not None and funcs:
        imports = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imports |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        feats = []
        if "logging" in imports:
            feats.append("logging")
        if "argparse" in imports:
            feats.append("argparse")
        if "dataclasses" in imports:
            feats.append("dataclasses")
        typed = [f for f in funcs if f.returns is not None and all(a.annotation for a in f.args.args if a.arg not in {"self", "cls"})]
        if len(funcs) >= 3 and len(typed) / len(funcs) >= 0.8:
            feats.append("tipado completo")
        custom_exc = [c.name for c in ast.walk(tree) if isinstance(c, ast.ClassDef)
                      and any("Error" in ast.unparse(b) or "Exception" in ast.unparse(b) for b in c.bases)]
        if custom_exc:
            feats.append("excepciones propias")
        if len(feats) >= 2:
            signals["S8"].set(len(feats) / 3, [", ".join(feats)])

    # S9 dependencias inexistentes / APIs obsoletas
    s9_evidence, s9_intensity = [], 0.0
    if tree is not None:
        base_dir = Path(path).parent if path else Path(".")
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                mods.add(n.module.split(".")[0])
        stdlib = set(getattr(sys, "stdlib_module_names", ()))
        third = {m for m in mods if m not in stdlib and not (base_dir / f"{m}.py").exists()
                 and not (base_dir / m).is_dir()}
        unresolved = sorted(m for m in third if importlib.util.find_spec(m) is None)
        if online:
            missing = []
            for m in unresolved:
                exists = pypi_exists(ALIASES.get(m, m.replace("_", "-")))
                if exists is False:
                    missing.append(m)
            if missing:
                s9_intensity = 1.0
                s9_evidence.append(f"No existen en PyPI: {', '.join(missing)}")
            elif unresolved:
                s9_evidence.append(f"No instalados pero existen en PyPI: {', '.join(unresolved[:4])}")
        elif unresolved:
            s9_evidence.append(f"No instalados localmente (sin --online no se puede verificar): {', '.join(unresolved[:4])}")
        dotted_names = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute):
                parts, cur = [], n
                while isinstance(cur, ast.Attribute):
                    parts.append(cur.attr)
                    cur = cur.value
                if isinstance(cur, ast.Name):
                    dotted_names.add(".".join([cur.id, *reversed(parts)]))
        deprecated = sorted(dotted_names & DEPRECATED) + sorted(mods & REMOVED_MODULES)
        if deprecated:
            s9_intensity = max(s9_intensity, min(1, len(deprecated) / 2) * 0.6)
            s9_evidence.append(f"APIs/módulos obsoletos: {', '.join(deprecated[:4])}")
        if s9_intensity > 0 or s9_evidence:
            signals["S9"].set(s9_intensity, s9_evidence)
            if not online:
                signals["S9"].evidence.append("Verificación PyPI no solicitada")

    # S10 valores de ejemplo
    strings = [n.value for n in (ast.walk(tree) if tree else []) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    examples = sorted({m.group(0) for s in strings for m in [EXAMPLE_VALUES.search(s)] if m})
    if examples:
        signals["S10"].set(len(examples) / 2, [", ".join(examples[:4])])

    # H1 ortografia (solo comentarios, solo ingles: el diccionario espanol de
    # pyspellchecker marca como error formas verbales validas; v1 tras diagnostico)
    if _SpellChecker is not None and tree is not None:
        comment_text = " ".join(c[1] for c in comments)
        tokens = [w.lower() for w in re.findall(r"[A-Za-z']+", comment_text)]
        es, en = sum(w in ES_WORDS for w in tokens), sum(w in EN_WORDS for w in tokens)
        if len(tokens) >= 15 and en >= 3 and en > es:
            known_text = " ".join(
                [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)]
                + [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)]
                + [f.name for f in funcs]
                + [v for v in strings_all(tree)]
            )
            known = set(_words(known_text))
            spell = _SpellChecker(language="en")
            cand = {w for w in tokens if len(w) >= 5 and w.isalpha() and w not in known}
            typos = []
            for w in sorted(spell.unknown(cand)):
                near = spell.edit_distance_1(w) & set(spell.known(spell.edit_distance_1(w)))
                if near:
                    typos.append(w)
            if len(typos) >= 2 and len(typos) / len(tokens) >= 0.02:
                signals["H1"].set(len(typos) / 4, [f"posibles errores: {', '.join(typos[:5])}"])
        else:
            signals["H1"].evaluated = False
    else:
        signals["H1"].evaluated = False

    # H2 estilos mezclados
    if tree is not None:
        flags = []
        quote_tokens = []
        try:
            for tok in tokenize.generate_tokens(io.StringIO(source).readline):
                if tok.type == tokenize.STRING and not tok.string.startswith(('"""', "'''")) and \
                        not re.match(r"^[rRbBuUfF]*(\"\"\"|''')", tok.string):
                    body = re.sub(r"^[rRbBuUfF]*", "", tok.string)
                    if (body[0] == "'" and '"' not in body) or (body[0] == '"' and "'" not in body):
                        quote_tokens.append(body[0])
        except (tokenize.TokenError, IndentationError, SyntaxError):
            pass
        if len(quote_tokens) >= 8:
            share = quote_tokens.count("'") / len(quote_tokens)
            if 0.25 <= share <= 0.75:
                flags.append(f"comillas simples y dobles mezcladas ({share:.0%} simples)")
        names = {n.name for n in funcs} | {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        camel = {n for n in names if re.match(r"^[a-z]+[A-Z]", n)}
        snake = {n for n in names if re.match(r"^[a-z]+_[a-z_0-9]+$", n)}
        if len(camel) >= 2 and len(snake) >= 2:
            flags.append("camelCase y snake_case mezclados")
        if any(ln.startswith("\t") for ln in lines) and any(ln.startswith("  ") for ln in lines):
            flags.append("tabuladores y espacios mezclados")
        if flags:
            signals["H2"].set(len(flags) / 2, flags)

    # H3 restos de depuracion
    debug = []
    if tree is not None:
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print" and n.args:
                a = n.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and re.match(
                        r"^\s*(aqui|aquí|aca|acá|here|debug|test|prueba|xxx+|\d+|ok|hola|asd+|llego|llegó)\W*$", a.value, re.I):
                    debug.append(f"L{n.lineno}: print({a.value!r})")
        ctx = Context(source, tree, config)
        debug += [f"L{ln}: {msg}" for ln, msg in commented_code(ctx)]
    if debug:
        signals["H3"].set(len(debug) / 3, debug)

    # H4 contexto real
    ctx_hits = []
    for _, text, _ in comments:
        if re.search(r"\b(todo|fixme|hack|xxx|workaround|kludge|temporal|por ahora|arreglar|parche)\b", text, re.I) \
                or re.search(r"#\d{2,}|\b[A-Z]{2,6}-\d+\b|\b\d{4}-\d{2}-\d{2}\b|\b(bug|issue|ticket|jira)\s*#?\d+", text, re.I):
            ctx_hits.append(text[:60])
    if ctx_hits:
        signals["H4"].set(len(ctx_hits) / 2, ctx_hits)

    # H5 errores de logica
    if tree is not None:
        from .analyzer import analyze_source

        bugs = [f for f in analyze_source(source, config) if f.rule_id in {"1.08", "1.09", "1.10", "1.13", "1.14"}]
        if bugs:
            signals["H5"].set(len(bugs) / 2, [f"{b.rule_id} en L{b.line}: {b.title}" for b in bugs])

    # S11 / H6 historial git
    commits = _git_commits(Path(path)) if (use_git and path) else None
    if commits is None:
        signals["S11"].evaluated = signals["H6"].evaluated = False
    else:
        if commits == 1:
            signals["S11"].set(1.0 if code_lines > 100 else 0.5, ["Un único commit en el historial"])
        if commits >= 2:
            signals["H6"].set(1.0 if commits >= 5 else 0.6 if commits >= 3 else 0.3,
                              [f"{commits} commits en el historial"])

    # S12 ausencia de senales humanas
    if code_lines >= 50 and all(signals[h].intensity == 0 for h in ("H2", "H3", "H4", "H5")) and \
            (not signals["H1"].evaluated or signals["H1"].intensity == 0):
        signals["S12"].set(1.0, ["Sin typos, restos de depuración, contexto real ni estilos mezclados"])

    probability = max(0.0, min(100.0, sum(s.points for s in signals.values())))
    evidence_count = sum(1 for s in signals.values() if s.intensity >= 0.3)
    if code_lines < 50 or evidence_count < 3:
        confidence = "Baja"
    elif evidence_count >= 5 and code_lines >= 150:
        confidence = "Alta"
    else:
        confidence = "Media"
    if probability < 25:
        category = "Probablemente humano"
    elif probability < 50:
        category = "Indeterminado (inclina a humano)"
    elif probability < 75:
        category = "Indeterminado (inclina a IA / posible código asistido)"
    else:
        category = "Probablemente generado o muy asistido por IA"

    notes = []
    if _black is None:
        notes.append("black no instalado")
    if _SpellChecker is None:
        notes.append("pyspellchecker no instalado")
    if not online:
        notes.append("verificación en PyPI desactivada (use --online)")
    return {
        "probability": round(probability, 1),
        "confidence": confidence,
        "category": category,
        "code_lines": code_lines,
        "signals": [asdict(s) for s in signals.values()],
        "notes": notes,
        "warning": "Estimación probabilística: puede haber falsos positivos y negativos. "
                   "No usar como única base de una decisión.",
    }
