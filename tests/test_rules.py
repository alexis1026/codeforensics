"""Cada regla se prueba con su fragmento positivo y su version corregida."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fragments import FRAGMENTS  # noqa: E402

from codeforensics.analyzer import analyze_source  # noqa: E402
from codeforensics.rules import RULES  # noqa: E402


def ids(source):
    return {f.rule_id for f in analyze_source(source)}


def test_catalogo_tiene_42_reglas_en_3_practicas():
    assert len(RULES) == 42
    assert {r.practice for r in RULES} == {"P1", "P2", "P3"}
    for practice in ("P1", "P2", "P3"):
        assert len([r for r in RULES if r.practice == practice]) == 14


def test_todas_las_reglas_tienen_fragmentos():
    assert {r.rule_id for r in RULES} == set(FRAGMENTS)


@pytest.mark.parametrize("rule_id", sorted(FRAGMENTS))
def test_regla_detecta_caso_positivo(rule_id):
    assert rule_id in ids(FRAGMENTS[rule_id]["pos"]), f"La regla {rule_id} no detectó su caso positivo"


@pytest.mark.parametrize("rule_id", sorted(FRAGMENTS))
def test_regla_no_dispara_en_version_corregida(rule_id):
    assert rule_id not in ids(FRAGMENTS[rule_id]["neg"]), f"Falso positivo de {rule_id} en la versión corregida"


def test_error_de_sintaxis_se_reporta():
    result = analyze_source("def f(:\n    pass\n")
    assert result and result[0].rule_id == "0.00"


def test_division_de_rutas_pathlib_no_es_falso_positivo():
    from fragments import EXTRA_NEGATIVES

    for rule_id, code in EXTRA_NEGATIVES.items():
        assert rule_id.rstrip("b") not in ids(code)


def test_recurso_devuelto_o_guardado_no_es_falso_positivo():
    assert "1.06" not in ids('def f(n):\n    return (n, open(n))\n')
    assert "1.07" not in ids('import sqlite3\n\nclass A:\n    def __init__(self):\n        self.db = sqlite3.connect("a.db")\n')


def test_archivo_con_bom_utf8_se_analiza(tmp_path):
    """Windows (Bloc de notas, PowerShell 5.1) suele guardar UTF-8 con BOM."""
    from codeforensics.cli import audit
    from codeforensics.models import Config

    archivo = tmp_path / "con_bom.py"
    archivo.write_bytes(b"\xef\xbb\xbf" + 'clave = "x"\npassword = "admin123"\n'.encode("utf-8"))
    rules = {f["rule_id"] for f in audit(archivo, Config(), with_origin=False)["findings"]}
    assert "0.00" not in rules
    assert "2.01" in rules
