"""P1. Fiabilidad: manejo de errores, recursos y errores de logica tipicos."""

from __future__ import annotations

import ast

from . import FUNC_TYPES, call_name, dotted, names_in, rule, walk_scope

BROAD = {"Exception", "BaseException"}


def _handlers(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.ExceptHandler):
            yield node


@rule("1.01", "P1", "except desnudo", "Media", "CWE-396 · pylint W0702 · ruff E722")
def bare_except(ctx):
    for h in _handlers(ctx):
        if h.type is None:
            yield h.lineno, "Captura todas las excepciones, incluidas SystemExit y KeyboardInterrupt"


@rule("1.02", "P1", "Excepción demasiado amplia sin relanzar", "Media",
      "CWE-396 · ruff BLE001")
def broad_except(ctx):
    for h in _handlers(ctx):
        if isinstance(h.type, ast.Name) and h.type.id in BROAD:
            if not any(isinstance(n, ast.Raise) for b in h.body for n in ast.walk(b)):
                yield h.lineno, f"except {h.type.id} captura errores no previstos y no relanza"


def _trivial(stmt) -> bool:
    if isinstance(stmt, (ast.Pass, ast.Continue)):
        return True
    return (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)
            and (stmt.value.value is Ellipsis or isinstance(stmt.value.value, str)))


@rule("1.03", "P1", "Excepción silenciada", "Alta", "CWE-390 · bandit B110/B112")
def swallowed(ctx):
    for h in _handlers(ctx):
        if h.body and all(_trivial(s) for s in h.body):
            yield h.lineno, "El manejador no hace nada: el error se pierde sin registro"


@rule("1.04", "P1", "raise de excepción genérica", "Baja", "CWE-397")
def raise_generic(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Raise) and node.exc is not None:
            exc = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
            if isinstance(exc, ast.Name) and exc.id in BROAD:
                yield node.lineno, f"raise {exc.id} impide capturar el error de forma específica"


@rule("1.05", "P1", "return/break/continue dentro de finally", "Media", "CWE-584")
def jump_in_finally(ctx):
    def scan(stmts, in_loop):
        for s in stmts:
            if isinstance(s, ast.Return) or (
                isinstance(s, (ast.Break, ast.Continue)) and not in_loop
            ):
                yield s.lineno
            elif isinstance(s, (*FUNC_TYPES, ast.ClassDef)):
                continue
            else:
                loop = in_loop or isinstance(s, (ast.For, ast.While, ast.AsyncFor))
                for field in ("body", "orelse", "finalbody"):
                    yield from scan(getattr(s, field, []) or [], loop)
                for h in getattr(s, "handlers", []) or []:
                    yield from scan(h.body, loop)

    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Try):
            for line in scan(node.finalbody, False):
                yield line, "La salida dentro de finally descarta excepciones pendientes"


def _closed_later(ctx, call):
    """True si el recurso asignado a una variable se cierra en el mismo ambito."""
    parent = ctx.parent(call)
    if isinstance(parent, ast.Assign) and len(parent.targets) == 1 and isinstance(
        parent.targets[0], ast.Name
    ):
        var = parent.targets[0].id
        for n in ast.walk(ctx.scope(call)):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and n.func.attr in {"close", "shutdown", "quit"}
                    and isinstance(n.func.value, ast.Name) and n.func.value.id == var):
                return True
            if isinstance(n, ast.withitem) and isinstance(n.context_expr, ast.Name) \
                    and n.context_expr.id == var:
                return True
            if isinstance(n, ast.Return) and n.value is not None and var in names_in(n.value):
                return True  # el recurso se devuelve: otro lo cierra
    return False


def _unmanaged(ctx, call):
    parent = ctx.parent(call)
    if isinstance(parent, (ast.withitem, ast.Return)):
        return False  # administrado por with, o devuelto al llamador
    if isinstance(parent, (ast.Tuple, ast.List)) and isinstance(ctx.parent(parent), ast.Return):
        return False  # devuelto dentro de una tupla
    if isinstance(parent, ast.Assign) and all(isinstance(t, ast.Attribute) for t in parent.targets):
        return False  # guardado en un atributo: lo cierra otro metodo
    if isinstance(parent, ast.Call) and call_name(parent).endswith("closing"):
        return False
    if isinstance(parent, ast.Call) and call_name(parent).endswith(("enter_context",)):
        return False
    return not _closed_later(ctx, call)


@rule("1.06", "P1", "open() sin with ni close", "Media", "CWE-772 · ruff SIM115")
def open_without_with(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and call_name(node) in {"open", "io.open"}:
            if _unmanaged(ctx, node):
                yield node.lineno, "El archivo puede quedar abierto si ocurre un error"


RESOURCES = (
    "sqlite3.connect", "socket.socket", "socket.create_connection", "requests.Session",
    "psycopg2.connect", "pymysql.connect", "mysql.connector.connect", "smtplib.SMTP",
    "smtplib.SMTP_SSL", "ftplib.FTP", "urllib.request.urlopen", "urlopen",
)


@rule("1.07", "P1", "Conexión o recurso sin cerrar", "Media", "CWE-772", heuristic=True)
def connection_not_closed(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and call_name(node) in RESOURCES:
            if _unmanaged(ctx, node):
                yield node.lineno, f"{call_name(node)}() nunca se cierra de forma explícita"


@rule("1.08", "P1", "Argumento mutable por defecto", "Alta", "pylint W0102 · ruff B006")
def mutable_default(ctx):
    for fn in ctx.functions():
        defaults = list(fn.args.defaults) + [d for d in fn.args.kw_defaults if d is not None]
        for d in defaults:
            mutable = isinstance(d, (ast.List, ast.Dict, ast.Set)) or (
                isinstance(d, ast.Call) and call_name(d) in {"list", "dict", "set"}
            )
            if mutable:
                yield d.lineno, f"El valor por defecto se comparte entre llamadas de {fn.name}()"


def _is_len_call(node):
    return isinstance(node, ast.Call) and call_name(node) == "len"


def _const_ge1(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, int) and node.value >= 1


@rule("1.09", "P1", "Posible error off-by-one", "Alta", "CWE-193")
def off_by_one(ctx):
    for node in ast.walk(ctx.tree):
        # range(len(x) + 1)
        if isinstance(node, ast.Call) and call_name(node) == "range":
            for arg in node.args:
                if (isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add)
                        and ((_is_len_call(arg.left) and _const_ge1(arg.right))
                             or (_is_len_call(arg.right) and _const_ge1(arg.left)))):
                    yield node.lineno, "range(len(x) + k) recorre más índices de los que existen"
        # for i in range(len(x)): ... x[i + 1]
        if (isinstance(node, ast.For) and isinstance(node.target, ast.Name)
                and isinstance(node.iter, ast.Call) and call_name(node.iter) == "range"
                and len(node.iter.args) == 1 and _is_len_call(node.iter.args[0])
                and node.iter.args[0].args and isinstance(node.iter.args[0].args[0], ast.Name)):
            seq, idx = node.iter.args[0].args[0].id, node.target.id
            for sub in (n for b in node.body for n in ast.walk(b)):
                if (isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name)
                        and sub.value.id == seq and isinstance(sub.slice, ast.BinOp)
                        and isinstance(sub.slice.op, ast.Add)
                        and isinstance(sub.slice.left, ast.Name) and sub.slice.left.id == idx
                        and _const_ge1(sub.slice.right)):
                    yield sub.lineno, f"{seq}[{idx}+1] falla en la última iteración"
        # while i <= len(x)
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], ast.LtE):
            if _is_len_call(node.comparators[0]):
                yield node.lineno, "Comparar con <= len(x) permite un índice fuera de rango"


@rule("1.10", "P1", "Comparación incorrecta (None/booleanos/identidad)", "Media",
      "pylint C0121 · ruff E711/E712/F632")
def bad_comparison(ctx):
    for node in ast.walk(ctx.tree):
        if not isinstance(node, ast.Compare):
            continue
        for op, comp in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(comp, ast.Constant) \
                    and (comp.value is None or isinstance(comp.value, bool)):
                yield node.lineno, f"Usar 'is' (o la condición directa) en lugar de == {comp.value!r}"
            elif isinstance(op, (ast.Is, ast.IsNot)) and isinstance(comp, ast.Constant) \
                    and isinstance(comp.value, (str, bytes, int, float)) \
                    and not isinstance(comp.value, bool):
                yield node.lineno, "'is' con un literal compara identidad, no valor"


@rule("1.11", "P1", "Igualdad exacta con flotantes", "Baja", "CWE-1077", heuristic=True)
def float_equality(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Compare) and any(isinstance(o, (ast.Eq, ast.NotEq)) for o in node.ops):
            operands = [node.left, *node.comparators]
            if any(isinstance(o, ast.Constant) and isinstance(o.value, float) for o in operands):
                yield node.lineno, "Comparar flotantes con == es inexacto (usar math.isclose)"


def _guarded(ctx, node, var):
    scope = ctx.scope(node)
    for n in ast.walk(scope):
        if isinstance(n, (ast.If, ast.IfExp, ast.While, ast.Assert)):
            if var in names_in(n.test):
                return True
    cur = ctx.parent(node)
    while cur is not None and cur is not scope:
        if isinstance(cur, ast.Try):
            for h in cur.handlers:
                text = ast.dump(h.type) if h.type else "bare"
                if "ZeroDivisionError" in text or "Exception" in text or h.type is None:
                    return True
        cur = ctx.parent(cur)
    return False


def _numeric_left(node) -> bool:
    """El operando izquierdo es claramente numerico (evita confundir con Path / '/')."""
    return isinstance(node, (ast.Constant, ast.BinOp, ast.UnaryOp)) or (
        isinstance(node, ast.Call) and call_name(node) in {"sum", "len", "float", "int", "abs", "max", "min", "round"}
    )


def _imports_pathlib(ctx) -> bool:
    for n in ast.walk(ctx.tree):
        if isinstance(n, ast.ImportFrom) and n.module == "pathlib":
            return True
        if isinstance(n, ast.Import) and any(a.name == "pathlib" for a in n.names):
            return True
    return False


@rule("1.12", "P1", "División sin proteger contra cero", "Media", "CWE-369", heuristic=True)
def unguarded_division(ctx):
    paths = _imports_pathlib(ctx)
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if paths and isinstance(node.op, ast.Div) and not _numeric_left(node.left):
                continue  # probable operador / de pathlib
            if isinstance(node.op, ast.Mod) and isinstance(node.left, (ast.Constant, ast.JoinedStr)) \
                    and (not isinstance(node.left, ast.Constant) or isinstance(node.left.value, (str, bytes))):
                continue  # formato de cadenas con %, no modulo numerico
            right = node.right
            var = None
            if _is_len_call(right) and right.args and isinstance(right.args[0], ast.Name):
                var = right.args[0].id
            elif isinstance(right, ast.Name):
                var = right.id
            if var and not _guarded(ctx, node, var):
                yield node.lineno, f"El divisor depende de '{var}' y no se valida que sea distinto de 0"


@rule("1.13", "P1", "Modificar la colección mientras se itera", "Media", "Patrón clásico de Python")
def mutate_while_iterating(ctx):
    mutators = {"remove", "append", "insert", "pop", "extend", "clear"}
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.For) and isinstance(node.iter, ast.Name):
            name = node.iter.id
            for sub in (n for b in node.body for n in ast.walk(b)):
                if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)
                        and sub.func.attr in mutators and isinstance(sub.func.value, ast.Name)
                        and sub.func.value.id == name):
                    yield sub.lineno, f"'{name}' se modifica mientras se recorre"


@rule("1.14", "P1", "Bucle infinito sin salida", "Alta", "CWE-835")
def infinite_loop(ctx):
    def has_exit(stmts):
        for s in stmts:
            if isinstance(s, (ast.Return, ast.Raise)):
                return True
            if isinstance(s, ast.Break):
                return True
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) \
                    and call_name(s.value) in {"sys.exit", "exit", "quit", "os._exit"}:
                return True
            if isinstance(s, (ast.For, ast.While, ast.AsyncFor)):
                # un break interno no cuenta, pero return/raise si
                if any(isinstance(n, (ast.Return, ast.Raise)) for n in ast.walk(s)):
                    return True
                continue
            if isinstance(s, (*FUNC_TYPES, ast.ClassDef)):
                continue
            for field in ("body", "orelse", "finalbody"):
                if has_exit(getattr(s, field, []) or []):
                    return True
            for h in getattr(s, "handlers", []) or []:
                if has_exit(h.body):
                    return True
        return False

    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
            if any(isinstance(n, (ast.Yield, ast.YieldFrom, ast.Await)) for n in ast.walk(node)):
                continue
            if not has_exit(node.body):
                yield node.lineno, "while True sin break, return ni raise"
