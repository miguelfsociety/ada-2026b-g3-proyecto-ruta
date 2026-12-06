"""Modelos de datos de las dos partes del problema.

Convenciones (ver la formalización del informe):
- Las etapas y las interacciones se numeran desde 1 en la salida, pero
  internamente se guardan en listas indexadas desde 0.
- Los costos c_i y el presupuesto B son enteros, porque la programación
  dinámica indexa su tabla por presupuesto. Las duraciones t_i y las
  reducciones d_i pueden ser enteras o reales, con 0 <= d_i <= t_i.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite


@dataclass(frozen=True)
class Etapa:
    """Una etapa de la cadena: duración normal t, costo de acelerar c y reducción d."""

    t: float
    c: int
    d: float
    nombre: str = ""


@dataclass
class InstanciaAceleracion:
    """Parte 1: cadena de n etapas en serie y presupuesto B."""

    etapas: list[Etapa]
    presupuesto: int

    @property
    def n(self) -> int:
        return len(self.etapas)

    @property
    def duracion_normal(self) -> float:
        return sum(e.t for e in self.etapas)


@dataclass
class InstanciaAuditoria:
    """Parte 2: r categorías de riesgo y n interacciones candidatas.

    `interacciones[j]` es el conjunto de categorías (índices 0..r-1) que cubre
    la interacción j si se audita.
    """

    categorias: list[str]
    interacciones: list[frozenset[int]]
    nombres_interacciones: list[str] = field(default_factory=list)
    costos_interacciones: list[int | float] | None = None
    importancias_categorias: list[int] | None = None

    def __post_init__(self) -> None:
        if not self.nombres_interacciones:
            self.nombres_interacciones = [str(j + 1) for j in range(len(self.interacciones))]
        if self.importancias_categorias is None:
            self.importancias_categorias = [1] * len(self.categorias)
        else:
            if not isinstance(self.importancias_categorias, list):
                raise ValueError("las importancias de las categorías deben ser una lista")
            if len(self.importancias_categorias) != len(self.categorias):
                raise ValueError("debe haber una importancia por cada categoría")
        for importancia in self.importancias_categorias:
            if (isinstance(importancia, bool) or not isinstance(importancia, int)
                    or importancia <= 0):
                raise ValueError("las importancias de las categorías deben ser enteros positivos")
        if self.costos_interacciones is not None:
            if len(self.costos_interacciones) != len(self.interacciones):
                raise ValueError("debe haber un costo por cada interacción")
            for costo in self.costos_interacciones:
                if (isinstance(costo, bool) or not isinstance(costo, (int, float))
                        or costo < 0 or (isinstance(costo, float) and not isfinite(costo))):
                    raise ValueError("los costos de auditoría deben ser números finitos >= 0")

    @property
    def n(self) -> int:
        return len(self.interacciones)

    @property
    def r(self) -> int:
        return len(self.categorias)

    @property
    def d(self) -> int:
        """Máximo de categorías que cubre una sola interacción."""
        return max((len(s) for s in self.interacciones), default=0)


@dataclass
class InstanciaPresupuestoConjunto:
    """Datos de Variante 2, sin codificar compatibilidad entre acciones por etapa."""

    etapas: list[Etapa]
    auditoria: InstanciaAuditoria
    presupuesto: int


@dataclass
class InstanciaParalelo:
    """Etapas y dependencias de un proyecto representado como DAG."""

    etapas: list[Etapa]
    dependencias: list[tuple[str, str]]
    presupuesto: int


@dataclass
class Caso:
    """Un caso de prueba: puede traer una o las dos partes."""

    id: str
    aceleracion: InstanciaAceleracion | None
    auditoria: InstanciaAuditoria | None
    origen: str = ""
    formato: str = "propio"               # "propio" o "docente"
    notas: list[str] = field(default_factory=list)  # observaciones de la lectura
    variante: str | None = None
    instancia_conjunta: InstanciaPresupuestoConjunto | None = None
    instancia_paralelo: InstanciaParalelo | None = None
