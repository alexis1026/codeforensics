"""Registro de reglas y utilidades comunes para recorrer el AST."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Callable, Iterable

from ..models import Config

FUNC_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)


class Context:
    """Datos compartidos por todas las reglas para un archivo."""

    def __init__(self, source: str, tree: ast.AST, config: Config):
        self.source = source
        self.lines = source.splitlines()
        self.tree = tree
        self.config = config
        self.parents: dict[ast.AST, ast.AST] = {}
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                self.parents[child] = parent

    def parent(self, node: ast.AST):
        return self.parents.get(node)

    def scope(self, node: ast.AST) -> ast.AST:
        """Funcion o modulo que contiene el nodo."""
        current = self.parents.get(node)
        while current is not None and not isinstance(
            current, (*FUNC_TYPES, ast.Module, ast.Lambda)
        ):
            current = self.parents.get(current)
        return current or self.tree

    def functions(self) -> Iterable[ast.AST]:
        return (n for n in ast.walk(self.tree) if isinstance(n, FUNC_TYPES))


@dataclass
class RuleSpec:
    rule_id: str
    practice: str
    title: str
    severity: str
    reference: str
    heuristic: bool
    fn: Callable


RULES: list[RuleSpec] = []


def rule(rule_id, practice, title, severity, reference, heuristic=False):
    def decorator(fn):
        RULES.append(RuleSpec(rule_id, practice, title, severity, reference, heuristic, fn))
        return fn

    return decorator


def dotted(node: ast.AST) -> str:
    """Nombre punteado de Name/Attribute ('os.path.join'); '' si no aplica."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return ""


def call_name(node: ast.AST) -> str:
    return dotted(node.func) if isinstance(node, ast.Call) else ""


def names_in(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def walk_scope(node: ast.AST):
    """Recorre un nodo sin entrar en funciones o clases anidadas."""
    stack = list(ast.iter_child_nodes(node))
    while stack:
        current = stack.pop()
        yield current
        if isinstance(current, (*FUNC_TYPES, ast.ClassDef, ast.Lambda)):
            continue
        stack.extend(ast.iter_child_nodes(current))


# Las reglas se registran al importar los modulos.
from . import p1_reliability, p2_security, p3_maintainability  # noqa: E402,F401
