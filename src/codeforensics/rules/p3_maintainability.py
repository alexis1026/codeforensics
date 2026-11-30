"""P3. Mantenibilidad: complejidad, legibilidad y estructura."""

from __future__ import annotations

import ast
import io
import re
import tokenize

from . import FUNC_TYPES, Context, call_name, rule, walk_scope

COMPOUND = (ast.If, ast.For, ast.While, ast.AsyncFor, ast.Try, ast.With, ast.AsyncWith)
if hasattr(ast, "Match"):
    COMPOUND = (*COMPOUND, ast.Match)
if hasattr(ast, "TryStar"):
    COMPOUND = (*COMPOUND, ast.TryStar)


def _length(node) -> int:
    return (node.end_lineno or node.lineno) - node.lineno + 1


def complexity(fn) -> int:
    total = 1
    stack = list(ast.iter_child_nodes(fn))
    while stack:
        n = stack.pop()
        if isinstance(n, (*FUNC_TYPES, ast.Lambda, ast.ClassDef)):
            continue
        if isinstance(n, (ast.If, ast.For, ast.While, ast.AsyncFor, ast.ExceptHandler, ast.IfExp)):
            total += 1
        elif isinstance(n, ast.BoolOp):
            total += len(n.values) - 1
        elif isinstance(n, ast.comprehension):
            total += 1 + len(n.ifs)
        elif hasattr(ast, "match_case") and isinstance(n, ast.match_case):
            total += 1
        stack.extend(ast.iter_child_nodes(n))
    return total


def nesting(stmts, depth=0) -> int:
    deepest = depth
    for s in stmts:
        if not isinstance(s, COMPOUND):
            continue
        new = depth + 1
        deepest = max(deepest, new)
        deepest = max(deepest, nesting(s.body if hasattr(s, "body") and isinstance(s.body, list) else [], new))
        orelse = getattr(s, "orelse", []) or []
        if isinstance(s, ast.If) and len(orelse) == 1 and isinstance(orelse[0], ast.If):
            deepest = max(deepest, nesting(orelse, depth))  # elif: mismo nivel
        else:
            deepest = max(deepest, nesting(orelse, new))
        deepest = max(deepest, nesting(getattr(s, "finalbody", []) or [], new))
        for h in getattr(s, "handlers", []) or []:
            deepest = max(deepest, nesting(h.body, new))
        for case in getattr(s, "cases", []) or []:
            deepest = max(deepest, nesting(case.body, new))
    return deepest


@rule("3.01", "P3", "Función demasiado larga", "Media", "Clean Code · SRP")
def long_function(ctx):
    for fn in ctx.functions():
        n = _length(fn)
        if n > ctx.config.max_function_lines:
            yield fn.lineno, f"{fn.name}() tiene {n} líneas (umbral {ctx.config.max_function_lines})"


@rule("3.02", "P3", "Demasiados parámetros", "Media", "pylint R0913 · ruff PLR0913")
def many_params(ctx):
    for fn in ctx.functions():
        a = fn.args
        names = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
        names = [n for n in names if n not in {"self", "cls"}]
        n = len(names) + (1 if a.vararg else 0) + (1 if a.kwarg else 0)
        if n > ctx.config.max_params:
            yield fn.lineno, f"{fn.name}() recibe {n} parámetros (umbral {ctx.config.max_params})"


@rule("3.03", "P3", "Complejidad ciclomática alta", "Alta", "McCabe · ruff C901")
def high_complexity(ctx):
    for fn in ctx.functions():
        c = complexity(fn)
        if c > ctx.config.max_complexity:
            yield fn.lineno, f"{fn.name}() tiene complejidad ciclomática {c} (umbral {ctx.config.max_complexity})"


@rule("3.04", "P3", "Anidamiento excesivo", "Media", "pylint R1702 · Code Complete")
def deep_nesting(ctx):
    for fn in ctx.functions():
        d = nesting(fn.body)
        if d > ctx.config.max_nesting:
            yield fn.lineno, f"{fn.name}() anida {d} niveles (umbral {ctx.config.max_nesting})"


@rule("3.05", "P3", "Demasiadas ramas o sentencias", "Media", "pylint R0912/R0915")
def many_branches(ctx):
    for fn in ctx.functions():
        branches = statements = 0
        for n in walk_scope(fn):
            if isinstance(n, (ast.If, ast.For, ast.While, ast.AsyncFor, ast.ExceptHandler)):
                branches += 1
            if isinstance(n, ast.stmt):
                statements += 1
        if branches > ctx.config.max_branches:
            yield fn.lineno, f"{fn.name}() tiene {branches} ramas (umbral {ctx.config.max_branches})"
        elif statements > ctx.config.max_statements:
            yield fn.lineno, f"{fn.name}() tiene {statements} sentencias (umbral {ctx.config.max_statements})"


@rule("3.06", "P3", "Clase demasiado grande (God Object)", "Alta", "SOLID-SRP · pylint R0904")
def god_class(ctx):
    for cls in (n for n in ast.walk(ctx.tree) if isinstance(n, ast.ClassDef)):
        methods = sum(isinstance(s, FUNC_TYPES) for s in cls.body)
        if methods > ctx.config.max_class_methods or _length(cls) > ctx.config.max_class_lines:
            yield cls.lineno, f"{cls.name} tiene {methods} métodos y {_length(cls)} líneas"


WEAK_NAME = re.compile(r"^(tmp|temp|foo|bar|baz|aux|stuff|thing|var\d*|val\d*|data\d+|x\d+|obj\d*|res\d+|temp\d+)$")


@rule("3.07", "P3", "Nombres poco descriptivos", "Media", "Clean Code cap. 2 · pylint C0103")
def poor_names(ctx):
    seen = set()

    def in_local_construct(node):
        cur = ctx.parent(node)
        while cur is not None:
            if isinstance(cur, (ast.comprehension, ast.Lambda, ast.ListComp, ast.SetComp,
                                ast.DictComp, ast.GeneratorExp)):
                return True
            if isinstance(cur, (*FUNC_TYPES, ast.Module)):
                return False
            cur = ctx.parent(cur)
        return False

    candidates = []
    for n in ast.walk(ctx.tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and not in_local_construct(n):
            candidates.append((n.id, n, ctx.scope(n)))
        elif isinstance(n, ast.arg) and n.arg not in {"self", "cls"}:
            fn = ctx.parent(ctx.parent(n))  # arg -> arguments -> funcion
            if not isinstance(fn, ast.Lambda):
                candidates.append((n.arg, n, fn))
        elif isinstance(n, (*FUNC_TYPES, ast.ClassDef)):
            candidates.append((n.name, n, ctx.scope(n)))
    groups: dict[int, list] = {}
    for name, node, scope in candidates:
        short = len(name) == 1 and name not in ctx.config.allowed_short_names
        if (short or WEAK_NAME.match(name)) and (name, id(scope)) not in seen:
            seen.add((name, id(scope)))
            groups.setdefault(id(scope), []).append((name, node.lineno))
    for items in groups.values():
        names = ", ".join(n for n, _ in items)
        yield min(line for _, line in items), f"Nombres que no revelan su intención: {names}"


SNAKE = re.compile(r"^(__[a-z0-9_]+__|_{0,2}[a-z][a-z0-9_]*)$")
PASCAL = re.compile(r"^_?[A-Z][A-Za-z0-9]*$")
CAMEL = re.compile(r"^_?[a-z]+[A-Z]")
OVERRIDES = {"setUp", "tearDown", "setUpClass", "tearDownClass", "setUpModule", "tearDownModule"}


@rule("3.08", "P3", "Convención de nombres incumplida", "Baja", "PEP 8")
def naming_convention(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, FUNC_TYPES):
            parent = ctx.parent(node)
            overriding = isinstance(parent, ast.ClassDef) and parent.bases
            if not SNAKE.match(node.name) and node.name not in OVERRIDES and not overriding:
                yield node.lineno, f"La función '{node.name}' debería usar snake_case"
        elif isinstance(node, ast.ClassDef):
            if not PASCAL.match(node.name):
                yield node.lineno, f"La clase '{node.name}' debería usar PascalCase"
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and CAMEL.match(node.id):
            yield node.lineno, f"La variable '{node.id}' debería usar snake_case"


@rule("3.09", "P3", "Números mágicos", "Baja", "Clean Code · ruff PLR2004")
def magic_numbers(ctx):
    allowed = set(ctx.config.magic_allowed)
    reported = set()
    for node in ast.walk(ctx.tree):
        if isinstance(node, (ast.Compare, ast.BinOp)):
            operands = [node.left, *node.comparators] if isinstance(node, ast.Compare) \
                else ([] if isinstance(node.op, ast.Pow) else [node.left, node.right])
            for op in operands:
                if isinstance(op, ast.Constant) and isinstance(op.value, (int, float)) \
                        and not isinstance(op.value, bool) and op.value not in allowed:
                    top = ctx.parent(node)
                    while top is not None and not isinstance(top, ast.stmt):
                        top = ctx.parent(top)
                    if isinstance(top, ast.Assign) and isinstance(ctx.scope(top), ast.Module) \
                            and all(isinstance(t, ast.Name) and t.id.isupper() for t in top.targets):
                        continue
                    if op.lineno not in reported:
                        reported.add(op.lineno)
                        yield op.lineno, f"El literal {op.value!r} debería ser una constante con nombre"


@rule("3.10", "P3", "Estado global mutable", "Media", "pylint W0603 · Code Complete")
def global_state(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Global):
            yield node.lineno, f"global {', '.join(node.names)} introduce estado compartido"
    mutables = {t.id for s in ctx.tree.body if isinstance(s, ast.Assign)
                and isinstance(s.value, (ast.List, ast.Dict, ast.Set))
                for t in s.targets if isinstance(t, ast.Name)}
    if not mutables:
        return
    mutators = {"append", "extend", "insert", "pop", "remove", "clear", "update", "add", "setdefault"}
    for fn in ctx.functions():
        local = {n.id for n in walk_scope(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        local |= {a.arg for a in fn.args.args + fn.args.kwonlyargs}
        for n in walk_scope(fn):
            target = None
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in mutators \
                    and isinstance(n.func.value, ast.Name):
                target = n.func.value.id
            elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name):
                target = n.value.id
            if target in mutables and target not in local:
                yield n.lineno, f"{fn.name}() modifica la variable global '{target}'"


@rule("3.11", "P3", "Imports problemáticos", "Baja", "PEP 8 · ruff F403/F401")
def imports(ctx):
    imported = {}
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
            yield node.lineno, f"from {node.module} import * contamina el espacio de nombres"
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                continue
            if isinstance(ctx.parent(node), (ast.Try, ast.If)):
                continue
            for a in node.names:
                name = a.asname or a.name.split(".")[0]
                imported.setdefault(name, node.lineno)
    used = {n.id for n in ast.walk(ctx.tree) if isinstance(n, ast.Name)}
    exported = set()
    for n in ast.walk(ctx.tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in n.targets):
            exported |= {e.value for e in ast.walk(n.value) if isinstance(e, ast.Constant)}
    strings = " ".join(n.value for n in ast.walk(ctx.tree) if isinstance(n, ast.Constant) and isinstance(n.value, str))
    for name, line in imported.items():
        if name not in used and name not in exported and not re.search(rf"\b{re.escape(name)}\b", strings):
            yield line, f"El import '{name}' no se usa"


@rule("3.12", "P3", "Código duplicado", "Media", "DRY · pylint R0801")
def duplicated_code(ctx):
    window = 3
    seen = {}
    last_emitted = -10**9
    hits = []
    for node in ast.walk(ctx.tree):
        for field in ("body", "orelse", "finalbody"):
            stmts = getattr(node, field, None)
            if not isinstance(stmts, list) or len(stmts) < window:
                continue
            for i in range(len(stmts) - window + 1):
                chunk = stmts[i:i + window]
                span = (chunk[-1].end_lineno or chunk[-1].lineno) - chunk[0].lineno + 1
                if span < ctx.config.min_dup_lines:
                    continue
                key = tuple(ast.dump(s) for s in chunk)
                start, end = chunk[0].lineno, chunk[-1].end_lineno or chunk[-1].lineno
                prev = seen.get(key)
                if prev is None:
                    seen[key] = (start, end)
                elif start > prev[1] or end < prev[0]:
                    hits.append((max(start, prev[0]), min(start, prev[0])))
    for later, first in sorted(set(hits)):
        if later - last_emitted > ctx.config.min_dup_lines:
            last_emitted = later
            yield later, f"Bloque idéntico a otro que empieza en la línea {first}"


NOT_CODE = ("todo", "fixme", "xxx", "note", "type:", "noqa", "pylint", "pragma", "fmt:", "isort:", "region", "endregion")
CODE_STMTS = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Import, ast.ImportFrom, ast.Return, ast.If,
              ast.For, ast.While, ast.FunctionDef, ast.ClassDef, ast.Raise, ast.Delete, ast.With, ast.Try)


@rule("3.13", "P3", "Código comentado", "Baja", "Clean Code cap. 4 · ruff ERA001", heuristic=True)
def commented_code(ctx):
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(ctx.source).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        text = tok.string.lstrip("#").strip()
        if len(text) < 4 or text.lower().startswith(NOT_CODE) or text.startswith("!"):
            continue
        probe = text + " pass" if text.endswith(":") else text
        try:
            tree = ast.parse(probe)
        except SyntaxError:
            continue
        calls = [s for s in tree.body if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)]
        if any(isinstance(s, CODE_STMTS) for s in tree.body) or calls:
            yield tok.start[0], f"La línea comentada parece código: '{text[:40]}'"


@rule("3.14", "P3", "Falta de docstring en elemento público", "Baja", "PEP 257 · pylint C0116")
def missing_docstring(ctx):
    for node in ast.walk(ctx.tree):
        if not isinstance(node, (*FUNC_TYPES, ast.ClassDef)):
            continue
        if node.name.startswith("_") or node.name.startswith("test"):
            continue
        if not isinstance(ctx.parent(node), (ast.Module, ast.ClassDef)):
            continue
        if _length(node) < ctx.config.min_lines_for_docstring:
            continue
        if ast.get_docstring(node) is None:
            yield node.lineno, f"'{node.name}' no tiene docstring"
