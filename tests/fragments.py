"""Fragmentos etiquetados: un caso positivo y uno negativo (version correcta) por regla.

Cada regla tiene un fragmento que DEBE dispararla ('pos') y su version
corregida que NO debe dispararla ('neg'). Sirven como pruebas unitarias y
como conjunto de evaluacion por regla.
"""

from textwrap import dedent


def _d(code: str) -> str:
    return dedent(code).strip("\n") + "\n"


def _long_function(n: int) -> str:
    return "def f(x):\n" + "    x += 1\n" * n + "    return x\n"


def _many_ifs(n: int) -> str:
    body = "".join(f"    if x == {i}:\n        return {i}\n" for i in range(n))
    return "def f(x):\n" + body + "    return -1\n"


def _class_with(n: int) -> str:
    return "class Servicio:\n" + "".join(f"    def m{i}(self):\n        return {i}\n" for i in range(n))


def _no_doc(doc: bool) -> str:
    text = 'def procesar(items):\n' + ('    """Suma los precios."""\n' if doc else "")
    return text + "    total = 0\n    for it in items:\n        total += it.precio\n    return total\n"


FRAGMENTS = {
    "1.01": {"pos": _d("""
        try:
            x = int("a")
        except:
            print("error")
        """), "neg": _d("""
        try:
            x = int("a")
        except ValueError:
            print("error")
        """)},
    "1.02": {"pos": _d("""
        try:
            run()
        except Exception as e:
            print(e)
        """), "neg": _d("""
        try:
            run()
        except Exception as e:
            print(e)
            raise
        """)},
    "1.03": {"pos": _d("""
        try:
            x = int("a")
        except ValueError:
            pass
        """), "neg": _d("""
        try:
            x = int("a")
        except ValueError:
            print("dato inválido")
        """)},
    "1.04": {"pos": 'raise Exception("fallo")\n', "neg": 'raise ValueError("fallo")\n'},
    "1.05": {"pos": _d("""
        def f():
            try:
                return 1
            finally:
                return 2
        """), "neg": _d("""
        def f():
            try:
                return 1
            finally:
                print("fin")
        """)},
    "1.06": {"pos": 'data = open("a.txt").read()\n', "neg": _d("""
        with open("a.txt") as fh:
            data = fh.read()
        """)},
    "1.07": {"pos": _d("""
        import sqlite3
        conn = sqlite3.connect("a.db")
        conn.execute("select 1")
        """), "neg": _d("""
        import sqlite3
        conn = sqlite3.connect("a.db")
        conn.execute("select 1")
        conn.close()
        """)},
    "1.08": {"pos": _d("""
        def f(x, items=[]):
            items.append(x)
            return items
        """), "neg": _d("""
        def f(x, items=None):
            items = items or []
            items.append(x)
            return items
        """)},
    "1.09": {"pos": _d("""
        for i in range(len(lst) + 1):
            print(lst[i])
        """), "neg": _d("""
        for i in range(len(lst)):
            print(lst[i])
        """)},
    "1.10": {"pos": _d("""
        if x == None:
            pass
        """), "neg": _d("""
        if x is None:
            pass
        """)},
    "1.11": {"pos": _d("""
        if total == 0.1:
            pass
        """), "neg": _d("""
        import math
        if math.isclose(total, 0.1):
            pass
        """)},
    "1.12": {"pos": _d("""
        def avg(xs):
            return sum(xs) / len(xs)
        """), "neg": _d("""
        def avg(xs):
            if not xs:
                return 0
            return sum(xs) / len(xs)
        """)},
    "1.13": {"pos": _d("""
        for x in items:
            if x < 0:
                items.remove(x)
        """), "neg": _d("""
        for x in list(items):
            if x < 0:
                items.remove(x)
        """)},
    "1.14": {"pos": _d("""
        while True:
            n = input()
            print(n)
        """), "neg": _d("""
        while True:
            n = input()
            if n == "fin":
                break
            print(n)
        """)},
    "2.01": {"pos": 'password = "admin123"\n', "neg": 'password = os.environ["APP_PASSWORD"]\n'},
    "2.02": {"pos": _d("""
        def connect(host, password="secret123"):
            pass
        """), "neg": _d("""
        def connect(host, password=None):
            pass
        """)},
    "2.03": {"pos": 'cur.execute("SELECT * FROM t WHERE n = \'" + name + "\'")\n',
             "neg": 'cur.execute("SELECT * FROM t WHERE n = ?", (name,))\n'},
    "2.04": {"pos": "result = eval(expr)\n", "neg": "result = ast.literal_eval(expr)\n"},
    "2.05": {"pos": "subprocess.run(cmd, shell=True)\n", "neg": 'subprocess.run(["ls", "-l"])\n'},
    "2.06": {"pos": "obj = pickle.loads(blob)\n", "neg": "obj = json.loads(blob)\n"},
    "2.07": {"pos": "cfg = yaml.load(text)\n", "neg": "cfg = yaml.safe_load(text)\n"},
    "2.08": {"pos": "h = hashlib.md5(data).hexdigest()\n", "neg": "h = hashlib.sha256(data).hexdigest()\n"},
    "2.09": {"pos": "token = random.randint(100000, 999999)\n", "neg": "token = secrets.token_hex(16)\n"},
    "2.10": {"pos": "requests.get(url, verify=False, timeout=5)\n", "neg": "requests.get(url, timeout=5)\n"},
    "2.11": {"pos": "from flask import Flask\napp = Flask(__name__)\napp.run(debug=True)\n",
             "neg": "from flask import Flask\napp = Flask(__name__)\napp.run(debug=False)\n"},
    "2.12": {"pos": _d("""
        name = input("archivo: ")
        fh = open("/data/" + name)
        """), "neg": 'fh = open("/data/fijo.txt")\n'},
    "2.13": {"pos": "os.chmod(path, 0o777)\n", "neg": "os.chmod(path, 0o640)\n"},
    "2.14": {"pos": "requests.get(url)\n", "neg": "requests.get(url, timeout=10)\n"},
    "3.01": {"pos": _long_function(60), "neg": _long_function(5)},
    "3.02": {"pos": "def f(a, b, c, d, e, g):\n    return a\n", "neg": "def f(a, b, c):\n    return a\n"},
    "3.03": {"pos": _many_ifs(11), "neg": _many_ifs(3)},
    "3.04": {"pos": _d("""
        def f(a):
            for i in a:
                if i:
                    while i:
                        for j in i:
                            if j:
                                return j
        """), "neg": _d("""
        def f(a):
            for i in a:
                if i:
                    return i
        """)},
    "3.05": {"pos": "def f(x):\n" + "".join(f"    if x:\n        x -= {i}\n" for i in range(13)) + "    return x\n",
             "neg": "def f(x):\n" + "".join(f"    if x:\n        x -= {i}\n" for i in range(3)) + "    return x\n"},
    "3.06": {"pos": _class_with(22), "neg": _class_with(3)},
    "3.07": {"pos": "def f(d, t):\n    return d + t\n", "neg": "def sumar(precio, total):\n    return precio + total\n"},
    "3.08": {"pos": "def calcularTotal():\n    pass\n", "neg": "def calcular_total():\n    pass\n"},
    "3.09": {"pos": "def f(x):\n    return x * 3.14159\n", "neg": "PI = 3.14159\n\n\ndef f(x):\n    return x * PI\n"},
    "3.10": {"pos": _d("""
        counter = 0

        def inc():
            global counter
            counter += 1
        """), "neg": _d("""
        def inc(counter):
            return counter + 1
        """)},
    "3.11": {"pos": "import os\nimport sys\nprint(sys.argv)\n", "neg": "import os\nimport sys\nprint(sys.argv, os.name)\n"},
    "3.12": {"pos": _d("""
        def a(items):
            total = 0
            for it in items:
                total += it.price
            avg = total / len(items)
            print(avg)
            return avg

        def b(items):
            total = 0
            for it in items:
                total += it.price
            avg = total / len(items)
            print(avg)
            return avg
        """), "neg": _d("""
        def a(items):
            total = 0
            for it in items:
                total += it.price
            return total

        def b(items):
            names = []
            for it in items:
                names.append(it.name)
            return names
        """)},
    "3.13": {"pos": "# x = compute(5)\ny = 2\n", "neg": "# calcula el total de la compra\ny = 2\n"},
    "3.14": {"pos": _no_doc(False), "neg": _no_doc(True)},
}

# Casos negativos adicionales descubiertos durante la evaluacion (regresion).
EXTRA_NEGATIVES = {
    "1.12": 'from pathlib import Path\nruta = (base / nombre).resolve()\n',
    "1.12b": 'msg = "PASS %s" % clave\n',
}


import re as _re

_MODULES = ["os", "subprocess", "pickle", "json", "yaml", "hashlib", "random", "secrets", "requests",
            "ast", "sqlite3", "math"]


def augment(code: str) -> str:
    """Agrega los imports que un archivo real tendria (las herramientas de linea base
    resuelven nombres por sus imports; sin ellos quedarian en desventaja injusta)."""
    header = []
    for module in _MODULES:
        used = _re.search(r"\b" + module + r"\.", code)
        imported = _re.search(r"^\s*import " + module + r"\b", code, _re.M)
        if used and not imported:
            header.append(f"import {module}\n")
    return "".join(header) + code
