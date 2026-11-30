"""Esquema unico de hallazgos y configuracion de umbrales."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

SEVERITY_ORDER = {"Crítica": 0, "Alta": 1, "Media": 2, "Baja": 3, "Info": 4}

PRACTICES = {
    "P1": "Fiabilidad",
    "P2": "Seguridad",
    "P3": "Mantenibilidad",
}


@dataclass
class Finding:
    rule_id: str
    practice: str
    title: str
    severity: str
    confidence: str
    line: int
    evidence: str
    reference: str
    message: str
    source: str = "regla"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Config:
    """Umbrales orientativos (configurables)."""

    max_function_lines: int = 50
    max_params: int = 5
    max_complexity: int = 10
    max_nesting: int = 4
    max_branches: int = 12
    max_statements: int = 50
    max_class_methods: int = 20
    max_class_lines: int = 300
    min_lines_for_docstring: int = 5
    magic_allowed: tuple = (0, 1, -1, 2)
    min_dup_lines: int = 4
    allowed_short_names: tuple = ("i", "j", "k", "_", "e")
    disabled_rules: tuple = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        base = cls()
        for key, value in data.items():
            if hasattr(base, key):
                if isinstance(getattr(base, key), tuple):
                    value = tuple(value)
                setattr(base, key, value)
        return base
