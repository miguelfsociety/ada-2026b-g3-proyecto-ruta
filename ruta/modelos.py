"""Modelos de datos de las dos partes del problema y de sus variantes.

Convenciones (ver la formalización del informe):
- Las etapas y las interacciones se numeran desde 1 en la salida, pero
  internamente se guardan en listas indexadas desde 0.
- Los costos c_i y el presupuesto B son enteros, porque la programación
  dinámica indexa su tabla por presupuesto. Las duraciones t_i y las
  reducciones d_i pueden ser enteras o reales, con 0 <= d_i <= t_i.
- Variante de etapas en paralelo: el flujo es un grafo acíclico dirigido
  cuyas aristas (u, v) usan índices desde 0 y significan "u termina antes de
  que empiece v". Sin aristas explícitas (None) el flujo es la cadena 1..n.
- Variante de cobertura ponderada: cada interacción tiene un costo entero
  >= 0 y cada categoría una importancia entera >= 1 (por defecto, 1).
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Etapa:
    """Una etapa del flujo: duración normal t, costo de acelerar c y reducción d."""

    t: float
    c: int
    d: float
    nombre: str = ""


@dataclass
class InstanciaAceleracion:
    """Parte 1: n etapas y presupuesto B.

    Si `aristas` es None las etapas forman la cadena 1 -> 2 -> ... -> n (solución
    base). Si no, forman un grafo acíclico dirigido con esas aristas (variante de
    etapas en paralelo); los algoritmos calculan su propio orden topológico.
    """

    etapas: list[Etapa]
    presupuesto: int
    aristas: list[tuple[int, int]] | None = None

    @property
    def n(self) -> int:
        return len(self.etapas)

    @property
    def m(self) -> int:
        """Número de aristas del flujo (n - 1 en una cadena)."""
        return max(self.n - 1, 0) if self.aristas is None else len(self.aristas)

    @property
    def es_cadena(self) -> bool:
        return self.aristas is None

    @property
    def duracion_normal(self) -> float:
        """Suma de todas las duraciones (en una cadena es la duración del flujo)."""
        return sum(e.t for e in self.etapas)

    def aristas_efectivas(self) -> list[tuple[int, int]]:
        """Aristas del flujo; en una cadena, (i, i+1) para i = 0..n-2."""
        if self.aristas is None:
            return [(i, i + 1) for i in range(self.n - 1)]
        return list(self.aristas)

    def con_presupuesto(self, presupuesto: int) -> "InstanciaAceleracion":
        return InstanciaAceleracion(etapas=self.etapas, presupuesto=presupuesto, aristas=self.aristas)


@dataclass
class InstanciaAuditoria:
    """Parte 2: r categorías de riesgo y n interacciones candidatas.

    `interacciones[j]` es el conjunto de categorías (índices 0..r-1) que cubre
    la interacción j si se audita. `costos[j]` es lo que cuesta auditarla e
    `importancias[k]` el peso de la categoría k (variante ponderada); si no se
    dan, valen 1.
    """

    categorias: list[str]
    interacciones: list[frozenset[int]]
    nombres_interacciones: list[str] = field(default_factory=list)
    costos: list[int] = field(default_factory=list)
    importancias: list[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.nombres_interacciones:
            self.nombres_interacciones = [str(j + 1) for j in range(len(self.interacciones))]
        if not self.costos:
            self.costos = [1] * len(self.interacciones)
        if not self.importancias:
            self.importancias = [1] * len(self.categorias)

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

    @property
    def ponderada(self) -> bool:
        """True si algún costo o alguna importancia es distinto de 1."""
        return any(c != 1 for c in self.costos) or any(w != 1 for w in self.importancias)

    def peso(self, conjunto: frozenset[int] | set[int]) -> int:
        """Suma de las importancias de un conjunto de categorías."""
        return sum(self.importancias[k] for k in conjunto)

    @property
    def d_ponderado(self) -> int:
        """Máxima importancia total que cubre una sola interacción: máx_j w(S_j)."""
        return max((self.peso(s) for s in self.interacciones), default=0)

    @property
    def importancia_total(self) -> int:
        """W = suma de las importancias de las r categorías."""
        return sum(self.importancias)


@dataclass
class Caso:
    """Un caso de prueba: puede traer una o las dos partes y las variantes."""

    id: str
    aceleracion: InstanciaAceleracion | None
    auditoria: InstanciaAuditoria | None
    origen: str = ""
    formato: str = "propio"               # "propio" o "docente"
    notas: list[str] = field(default_factory=list)  # observaciones de la lectura
    variante: str | None = None           # parametros.variante del formato docente
    # Variante 1: candidatas con costo (auditoría completa y variaciones de cada etapa)
    auditoria_ponderada: InstanciaAuditoria | None = None
    # Variante 2: presupuesto único para acelerar y auditar
    presupuesto_conjunto: int | None = None
    # Etapas y flujo aunque el caso no traiga presupuesto propio de aceleración
    # (la variante 2 solo trae el presupuesto conjunto). Si no se da, es `aceleracion`.
    flujo: InstanciaAceleracion | None = None

    def __post_init__(self) -> None:
        if self.flujo is None:
            self.flujo = self.aceleracion
