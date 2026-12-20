"""Modelos de dominio (capa de logica de negocio). Dataclasses simples sin dependencias."""
from dataclasses import dataclass, field, asdict
from typing import Optional

CATEGORIES = ["CPU", "Motherboard", "RAM", "GPU", "PSU", "Case", "Storage"]
SINGLE_CATEGORIES = {"CPU", "Motherboard", "GPU", "PSU", "Case"}  # una sola unidad por configuracion


@dataclass
class Component:
    id: int
    category: str
    brand: str
    model: str
    reference_price_mxn: Optional[int]
    is_active: bool
    specs: dict = field(default_factory=dict)
    memory_types: list = field(default_factory=list)   # solo CPU
    form_factors: list = field(default_factory=list)   # solo Case
    sources: list = field(default_factory=list)

    @property
    def name(self):
        return f"{self.brand} {self.model}"

    def to_dict(self):
        d = asdict(self)
        d["name"] = self.name
        return d


@dataclass
class LogEntry:
    """Resultado de aplicar una regla (se persiste como validation_logs)."""
    rule_code: str
    status: str          # PASS | WARN | FAIL
    severity: str        # CRITICAL | WARNING | INFO
    message: str
    component_id: Optional[int] = None
    check: str = ""      # subverificacion (p. ej. tipo, frecuencia, capacidad)

    def to_dict(self):
        return asdict(self)


@dataclass
class PowerEstimate:
    estimated_watts: Optional[int]
    recommended_psu_watts: Optional[int]
    base_load_watts: int = 100
    safety_margin: float = 0.25
    warnings: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


@dataclass
class BuildRequest:
    name: str
    target_resolution: str
    workload_type: str
    items: list           # [{"component_id": int, "quantity": int}]
    user_id: Optional[int] = None
