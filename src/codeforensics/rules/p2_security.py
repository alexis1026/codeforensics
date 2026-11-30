"""P2. Seguridad: vulnerabilidades y configuraciones inseguras."""

from __future__ import annotations

import ast
import re

from . import FUNC_TYPES, call_name, dotted, names_in, rule

SECRET_NAME = re.compile(
    r"(pass(word|wd)?|pwd|secret|token|api[_-]?key|apikey|private[_-]?key|credential|auth[_-]?key)",
    re.I,
)
SECRET_SUFFIX_OK = ("_file", "_path", "_env", "_var", "_name", "_type", "_label", "_prompt",
                    "_field", "_header", "_url", "_endpoint", "_length", "_expiry", "_hint")
SQL_WORDS = re.compile(r"\b(select|insert|update|delete|drop|create|alter|replace)\b", re.I)


def _is_secret_name(name: str) -> bool:
    low = name.lower()
    return bool(SECRET_NAME.search(low)) and not low.endswith(SECRET_SUFFIX_OK)


def _real_secret(value) -> bool:
    return isinstance(value, ast.Constant) and isinstance(value.value, str) and len(value.value.strip()) >= 3


def _static_text(node) -> str:
    """Texto literal contenido en una expresion de cadena."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return " ".join(_static_text(v) for v in node.values)
    if isinstance(node, ast.BinOp):
        return _static_text(node.left) + " " + _static_text(node.right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return _static_text(node.func.value)
    return ""


def _dynamic_string(node) -> bool:
    if isinstance(node, ast.JoinedStr):
        return any(isinstance(v, ast.FormattedValue) for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return not (isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return isinstance(node.func.value, ast.Constant)
    return False


def _kw(call: ast.Call, name: str):
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


@rule("2.01", "P2", "Credencial literal en el código", "Crítica", "CWE-798 · bandit B105/B106")
def hardcoded_secret(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                name = t.id if isinstance(t, ast.Name) else (t.attr if isinstance(t, ast.Attribute) else "")
                if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) \
                        and isinstance(t.slice.value, str):
                    name = t.slice.value  # p. ej. app.config["SECRET_KEY"] = "..."
                if name and _is_secret_name(name) and node.value is not None and _real_secret(node.value):
                    yield node.lineno, f"'{name}' contiene un valor secreto escrito en el código"
        elif isinstance(node, ast.Dict):
            for key, val in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and isinstance(key.value, str) \
                        and _is_secret_name(key.value) and _real_secret(val):
                    yield key.lineno, f"La clave '{key.value}' contiene un valor secreto literal"
        elif isinstance(node, ast.Call):
            for k in node.keywords:
                if k.arg and _is_secret_name(k.arg) and _real_secret(k.value):
                    yield node.lineno, f"El argumento '{k.arg}' recibe un secreto literal"


@rule("2.02", "P2", "Credencial como valor por defecto", "Alta", "CWE-798 · bandit B107")
def default_secret(ctx):
    for fn in ctx.functions():
        args = fn.args
        pos = args.posonlyargs + args.args
        pairs = list(zip(pos[len(pos) - len(args.defaults):], args.defaults))
        pairs += [(a, d) for a, d in zip(args.kwonlyargs, args.kw_defaults) if d is not None]
        for arg, default in pairs:
            if _is_secret_name(arg.arg) and _real_secret(default):
                yield fn.lineno, f"El parámetro '{arg.arg}' tiene un secreto como valor por defecto"


def _sql_names(ctx, scope):
    """Variables del ambito construidas dinamicamente con texto SQL."""
    found = {}
    for n in ast.walk(scope):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            if _dynamic_string(n.value) and SQL_WORDS.search(_static_text(n.value)):
                found[n.targets[0].id] = n.lineno
    return found


@rule("2.03", "P2", "SQL construido por concatenación o formato", "Crítica", "CWE-89 · bandit B608")
def sql_injection(ctx):
    for node in ast.walk(ctx.tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"execute", "executemany", "executescript", "raw"} and node.args):
            continue
        arg = node.args[0]
        if _dynamic_string(arg) and SQL_WORDS.search(_static_text(arg)):
            yield node.lineno, "La consulta se arma con datos variables; usar parámetros (?)"
        elif isinstance(arg, ast.Name) and arg.id in _sql_names(ctx, ctx.scope(node)):
            yield node.lineno, f"'{arg.id}' se construyó por concatenación/formato y se ejecuta como SQL"


@rule("2.04", "P2", "Uso de eval/exec", "Crítica", "CWE-95 · bandit B307/B102")
def eval_exec(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            yield node.lineno, f"{node.func.id}() ejecuta código arbitrario"


SUBPROCESS = {"run", "call", "Popen", "check_output", "check_call", "getoutput", "getstatusoutput"}


@rule("2.05", "P2", "Ejecución insegura de comandos del sistema", "Alta", "CWE-78 · bandit B602/B605")
def os_command(ctx):
    for node in ast.walk(ctx.tree):
        if not isinstance(node, ast.Call):
            continue
        name = call_name(node)
        if name in {"os.system", "os.popen", "commands.getoutput"}:
            yield node.lineno, f"{name}() invoca una shell"
        elif name.startswith("subprocess.") and name.split(".")[-1] in SUBPROCESS:
            shell = _kw(node, "shell")
            if isinstance(shell, ast.Constant) and shell.value is True:
                yield node.lineno, "shell=True permite inyección de comandos"


@rule("2.06", "P2", "Deserialización insegura (pickle/marshal)", "Alta", "CWE-502 · bandit B301")
def unsafe_pickle(ctx):
    bad = {"pickle.load", "pickle.loads", "cPickle.load", "cPickle.loads", "marshal.load",
           "marshal.loads", "shelve.open", "dill.load", "dill.loads", "jsonpickle.decode"}
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and call_name(node) in bad:
            yield node.lineno, f"{call_name(node)}() puede ejecutar código al deserializar"


@rule("2.07", "P2", "yaml.load sin cargador seguro", "Alta", "CWE-502 · bandit B506")
def unsafe_yaml(ctx):
    for node in ast.walk(ctx.tree):
        if not isinstance(node, ast.Call):
            continue
        name = call_name(node)
        if name == "yaml.unsafe_load":
            yield node.lineno, "yaml.unsafe_load permite construir objetos arbitrarios"
        elif name == "yaml.load":
            loader = _kw(node, "Loader") or (node.args[1] if len(node.args) > 1 else None)
            if loader is None or "Safe" not in dotted(loader):
                yield node.lineno, "yaml.load sin SafeLoader permite ejecutar código"


@rule("2.08", "P2", "Algoritmo de hash débil (MD5/SHA-1)", "Media", "CWE-327/328 · bandit B324")
def weak_hash(ctx):
    weak = {"hashlib.md5", "hashlib.sha1"}
    for node in ast.walk(ctx.tree):
        if not isinstance(node, ast.Call):
            continue
        name = call_name(node)
        if name in weak:
            yield node.lineno, f"{name.split('.')[-1].upper()} no es adecuado para seguridad"
        elif name == "hashlib.new" and node.args and isinstance(node.args[0], ast.Constant) \
                and str(node.args[0].value).lower() in {"md5", "sha1"}:
            yield node.lineno, f"hashlib.new('{node.args[0].value}') es un hash débil"


SENSITIVE = re.compile(r"(token|passw|secret|key|otp|salt|nonce|session|csrf)", re.I)


@rule("2.09", "P2", "random usado para valores sensibles", "Media", "CWE-330 · bandit B311")
def insecure_random(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(SENSITIVE.search(n) for n in names) and any(
                call_name(c).startswith("random.") for c in ast.walk(node.value) if isinstance(c, ast.Call)
            ):
                yield node.lineno, "random no es criptográficamente seguro; usar el módulo secrets"
    for fn in ctx.functions():
        if re.search(r"(token|password|secret|key)", fn.name, re.I):
            for c in ast.walk(fn):
                if isinstance(c, ast.Call) and call_name(c).startswith("random."):
                    yield c.lineno, f"{fn.name}() genera valores sensibles con random"
                    break


@rule("2.10", "P2", "Verificación TLS/certificados desactivada", "Alta", "CWE-295 · bandit B501")
def tls_disabled(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call):
            verify = _kw(node, "verify")
            if isinstance(verify, ast.Constant) and verify.value is False:
                yield node.lineno, "verify=False desactiva la validación del certificado"
            elif call_name(node) == "ssl._create_unverified_context":
                yield node.lineno, "Contexto SSL sin verificación"
        elif isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Attribute) and t.attr == "check_hostname" for t in node.targets
        ) and isinstance(node.value, ast.Constant) and node.value.value is False:
            yield node.lineno, "check_hostname=False desactiva la validación del host"
        elif isinstance(node, ast.Attribute) and node.attr == "CERT_NONE":
            yield node.lineno, "ssl.CERT_NONE desactiva la validación del certificado"


@rule("2.11", "P2", "Modo depuración activo", "Media", "CWE-489 · bandit B201")
def debug_mode(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "run":
            debug = _kw(node, "debug")
            if isinstance(debug, ast.Constant) and debug.value is True:
                yield node.lineno, "debug=True expone el depurador y datos internos"
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and node.value.value is True:
            for t in node.targets:
                if (isinstance(t, ast.Name) and t.id == "DEBUG") or (
                    isinstance(t, ast.Attribute) and t.attr == "debug"
                ):
                    yield node.lineno, "DEBUG activado en el código"


def _tainted(scope) -> set[str]:
    tainted = set()
    for n in ast.walk(scope):
        if isinstance(n, ast.Assign):
            for c in ast.walk(n.value):
                text = dotted(c.func) if isinstance(c, ast.Call) else dotted(c) if isinstance(c, ast.Attribute) else ""
                if text == "input" or text.startswith("request.") or text.startswith("sys.argv") or \
                        (isinstance(c, ast.Subscript) and dotted(c.value).startswith(("request.", "sys.argv"))):
                    for t in n.targets:
                        if isinstance(t, ast.Name):
                            tainted.add(t.id)
    return tainted


@rule("2.12", "P2", "Ruta de archivo construida con entrada del usuario", "Alta", "CWE-22",
      heuristic=True)
def path_traversal(ctx):
    sinks = {"open", "io.open", "os.path.join", "send_file", "send_from_directory", "os.remove",
             "os.unlink", "shutil.rmtree", "shutil.copy"}
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and call_name(node) in sinks and node.args:
            tainted = _tainted(ctx.scope(node))
            if names_in(node.args[0]) & tainted or any(
                isinstance(c, ast.Call) and call_name(c) == "input" for c in ast.walk(node.args[0])
            ):
                yield node.lineno, "La ruta depende de la entrada del usuario sin normalizar ni validar"


@rule("2.13", "P2", "Permisos excesivos en archivos", "Media", "CWE-732 · bandit B103")
def chmod_world(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call) and call_name(node) in {"os.chmod", "os.fchmod"} and len(node.args) >= 2:
            mode = node.args[1]
            if isinstance(mode, ast.Constant) and isinstance(mode.value, int) and mode.value & 0o002:
                yield node.lineno, f"Permisos {oct(mode.value)}: escritura para cualquier usuario"


HTTP = {"get", "post", "put", "delete", "patch", "head", "request", "options"}


@rule("2.14", "P2", "Petición HTTP sin timeout", "Media", "CWE-400 · bandit B113")
def no_timeout(ctx):
    for node in ast.walk(ctx.tree):
        if isinstance(node, ast.Call):
            name = call_name(node)
            if name.startswith("requests.") and name.split(".")[-1] in HTTP:
                has = _kw(node, "timeout") is not None or any(k.arg is None for k in node.keywords)
                if not has:
                    yield node.lineno, f"{name}() puede quedar bloqueada indefinidamente"
