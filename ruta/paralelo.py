"""Optimización exacta de aceleraciones para etapas conectadas como un DAG."""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from heapq import heappop, heappush
from math import isfinite

from .modelos import Etapa, InstanciaParalelo


class ErrorInstanciaParalelo(ValueError):
    """La instancia paralela no representa un DAG válido."""


@dataclass
class ResultadoParalelo:
    duracion_inicial: int | float
    duracion_optimizada: int | float
    presupuesto_disponible: int
    presupuesto_utilizado: int
    etapas_aceleradas: list[str]
    etapas: list[dict]
    orden_topologico: list[str]
    rutas_criticas_iniciales: list[list[str]]
    rutas_criticas_finales: list[list[str]]
    traza: dict = field(default_factory=dict)

    @property
    def ruta_critica_final(self) -> list[str]:
        return self.rutas_criticas_finales[0]

    @property
    def ruta_critica_inicial(self) -> list[str]:
        return self.rutas_criticas_iniciales[0]

    def como_dict(self) -> dict:
        return {
            "factible": True,
            "duracion_inicial": self.duracion_inicial,
            "duracion_optimizada": self.duracion_optimizada,
            "presupuesto_disponible": self.presupuesto_disponible,
            "presupuesto_utilizado": self.presupuesto_utilizado,
            "presupuesto_respetado": self.presupuesto_utilizado <= self.presupuesto_disponible,
            "etapas_aceleradas": self.etapas_aceleradas,
            "etapas": self.etapas,
            "orden_topologico": self.orden_topologico,
            "ruta_critica_inicial": self.ruta_critica_inicial,
            "rutas_criticas_iniciales": self.rutas_criticas_iniciales,
            "ruta_critica_final": self.ruta_critica_final,
            "rutas_criticas_finales": self.rutas_criticas_finales,
        }


def _preparar(inst: InstanciaParalelo) -> tuple[
    list[str], dict[str, list[str]], dict[str, list[str]], dict[str, Etapa]
]:
    if not isinstance(inst.presupuesto, int) or isinstance(inst.presupuesto, bool):
        raise ErrorInstanciaParalelo("el presupuesto debe ser un entero >= 0")
    if inst.presupuesto < 0:
        raise ErrorInstanciaParalelo("el presupuesto debe ser un entero >= 0")
    if not inst.etapas:
        raise ErrorInstanciaParalelo("la instancia debe tener al menos una etapa")

    por_id: dict[str, Etapa] = {}
    for etapa in inst.etapas:
        nombre = etapa.nombre
        if not isinstance(nombre, str) or not nombre:
            raise ErrorInstanciaParalelo("cada etapa debe tener un identificador no vacío")
        if nombre in por_id:
            raise ErrorInstanciaParalelo(f"identificador de etapa repetido: {nombre}")
        if (isinstance(etapa.c, bool) or not isinstance(etapa.c, int) or etapa.c < 0):
            raise ErrorInstanciaParalelo(
                f"el costo de aceleración de {nombre} debe ser un entero >= 0"
            )
        if (isinstance(etapa.t, bool) or not isinstance(etapa.t, (int, float))
                or isinstance(etapa.d, bool) or not isinstance(etapa.d, (int, float))):
            raise ErrorInstanciaParalelo(
                f"duración y reducción de {nombre} deben ser números finitos"
            )
        if (not _es_finito(etapa.t) or not _es_finito(etapa.d)
                or etapa.t < 0 or etapa.d < 0 or etapa.d > etapa.t):
            raise ErrorInstanciaParalelo(
                f"{nombre} debe cumplir 0 <= reducción <= duración, con valores finitos"
            )
        por_id[nombre] = etapa

    sucesores = {nombre: [] for nombre in por_id}
    predecesores = {nombre: [] for nombre in por_id}
    aristas_vistas: set[tuple[str, str]] = set()
    for arista in inst.dependencias:
        if (not isinstance(arista, (tuple, list)) or len(arista) != 2
                or not all(isinstance(extremo, str) for extremo in arista)):
            raise ErrorInstanciaParalelo("cada dependencia debe ser un par (origen, destino)")
        origen, destino = arista
        if origen not in por_id or destino not in por_id:
            raise ErrorInstanciaParalelo(
                f"dependencia con etapa desconocida: {origen!r} -> {destino!r}"
            )
        if origen == destino:
            raise ErrorInstanciaParalelo(f"la etapa {origen} depende de sí misma")
        if (origen, destino) in aristas_vistas:
            raise ErrorInstanciaParalelo(
                f"dependencia repetida: {origen} -> {destino}"
            )
        aristas_vistas.add((origen, destino))
        sucesores[origen].append(destino)
        predecesores[destino].append(origen)

    grado = {nombre: len(predecesores[nombre]) for nombre in por_id}
    listos: list[str] = []
    for nombre, cantidad in grado.items():
        if cantidad == 0:
            heappush(listos, nombre)

    orden: list[str] = []
    while listos:
        actual = heappop(listos)
        orden.append(actual)
        for destino in sucesores[actual]:
            grado[destino] -= 1
            if grado[destino] == 0:
                heappush(listos, destino)

    if len(orden) != len(por_id):
        ciclicos = sorted(nombre for nombre, cantidad in grado.items() if cantidad > 0)
        raise ErrorInstanciaParalelo(
            f"el flujo contiene un ciclo; etapas pendientes: {ciclicos}"
        )
    return orden, predecesores, sucesores, por_id


def _es_finito(valor: int | float) -> bool:
    if isinstance(valor, int):
        return True
    return isfinite(valor)


def orden_topologico(inst: InstanciaParalelo) -> list[str]:
    """Valida la instancia y devuelve un orden topológico determinista."""
    return _preparar(inst)[0]


def _calcular_llegadas(
    orden: list[str],
    predecesores: dict[str, list[str]],
    sucesores: dict[str, list[str]],
    por_id: dict[str, Etapa],
    aceleradas: set[str],
) -> tuple[Fraction, dict[str, Fraction]]:
    llegada: dict[str, Fraction] = {}
    for nombre in orden:
        llegada_previa = max(
            (llegada[predecesor] for predecesor in predecesores[nombre]),
            default=Fraction(0),
        )
        etapa = por_id[nombre]
        duracion = Fraction(str(etapa.t))
        if nombre in aceleradas:
            duracion -= Fraction(str(etapa.d))
        llegada[nombre] = llegada_previa + duracion
    finales = [nombre for nombre in orden if not sucesores[nombre]]
    return max(llegada[nombre] for nombre in finales), llegada


def _numero_salida(valor: Fraction) -> int | float:
    if valor.denominator == 1:
        return valor.numerator
    return float(valor)


def _rutas_criticas(
    orden: list[str],
    predecesores: dict[str, list[str]],
    sucesores: dict[str, list[str]],
    llegada: dict[str, Fraction],
    duracion_proyecto: Fraction,
) -> list[list[str]]:
    criticos: dict[str, list[str]] = {}
    for nombre in orden:
        anteriores = predecesores[nombre]
        if not anteriores:
            criticos[nombre] = []
            continue
        mejor_llegada = max(llegada[anterior] for anterior in anteriores)
        criticos[nombre] = [
            anterior for anterior in anteriores if llegada[anterior] == mejor_llegada
        ]

    finales = [
        nombre for nombre in orden
        if not sucesores[nombre] and llegada[nombre] == duracion_proyecto
    ]
    rutas: list[list[str]] = []
    pendientes = [(final, [final]) for final in finales]
    while pendientes:
        actual, ruta_invertida = pendientes.pop()
        if not criticos[actual]:
            rutas.append(list(reversed(ruta_invertida)))
            continue
        pendientes.extend(
            (anterior, ruta_invertida + [anterior])
            for anterior in criticos[actual]
        )
    rutas.sort()
    return rutas


def calcular_ruta_critica(
    inst: InstanciaParalelo, etapas_aceleradas: set[str] | None = None
) -> tuple[int | float, list[list[str]]]:
    """Calcula la duración y todas las rutas críticas para una selección dada."""
    orden, predecesores, sucesores, por_id = _preparar(inst)
    aceleradas = etapas_aceleradas or set()
    desconocidas = aceleradas - por_id.keys()
    if desconocidas:
        raise ErrorInstanciaParalelo(
            f"etapas aceleradas desconocidas: {sorted(desconocidas)}"
        )
    duracion, llegada = _calcular_llegadas(
        orden, predecesores, sucesores, por_id, aceleradas
    )
    rutas = _rutas_criticas(orden, predecesores, sucesores, llegada, duracion)
    return _numero_salida(duracion), rutas


def resolver(inst: InstanciaParalelo) -> ResultadoParalelo:
    """Enumera las aceleraciones factibles y minimiza la ruta crítica del DAG."""
    orden, predecesores, sucesores, etapas_por_id = _preparar(inst)
    ids = sorted(etapas_por_id)

    duracion_inicial, llegada_inicial = _calcular_llegadas(
        orden, predecesores, sucesores, etapas_por_id, set()
    )
    rutas_iniciales = _rutas_criticas(
        orden, predecesores, sucesores, llegada_inicial, duracion_inicial
    )

    mejor: tuple[Fraction, int, tuple[str, ...]] | None = None
    combinaciones_totales = 1 << len(ids)
    descartadas_presupuesto = 0
    evaluadas = 0
    for mascara in range(combinaciones_totales):
        seleccion = tuple(
            ids[indice] for indice in range(len(ids)) if mascara >> indice & 1
        )
        costo = sum(etapas_por_id[nombre].c for nombre in seleccion)
        if costo > inst.presupuesto:
            descartadas_presupuesto += 1
            continue
        evaluadas += 1
        duracion, _ = _calcular_llegadas(
            orden, predecesores, sucesores, etapas_por_id, set(seleccion)
        )
        candidato = (duracion, costo, seleccion)
        if mejor is None or candidato < mejor:
            mejor = candidato

    if mejor is None:
        raise RuntimeError("la selección vacía debe ser factible con presupuesto no negativo")

    duracion_optimizada, costo_utilizado, etapas_aceleradas = mejor
    seleccion_set = set(etapas_aceleradas)
    duracion_recalculada, llegada_final = _calcular_llegadas(
        orden, predecesores, sucesores, etapas_por_id, seleccion_set
    )
    rutas_finales = _rutas_criticas(
        orden, predecesores, sucesores, llegada_final, duracion_recalculada
    )
    costo_recalculado = sum(etapas_por_id[nombre].c for nombre in etapas_aceleradas)
    detalles_etapas = [
        {
            "id": etapa.nombre,
            "acelerada": etapa.nombre in seleccion_set,
            "costo_aceleracion": etapa.c,
            "reduccion_disponible": etapa.d,
            "duracion_normal": etapa.t,
            "duracion_efectiva": _numero_salida(
                Fraction(str(etapa.t)) - (
                    Fraction(str(etapa.d)) if etapa.nombre in seleccion_set else Fraction(0)
                )
            ),
        }
        for etapa in sorted(inst.etapas, key=lambda elemento: elemento.nombre)
    ]
    verificacion = {
        "presupuesto_respetado": costo_recalculado <= inst.presupuesto,
        "costo_reconstruido_coincide": costo_recalculado == costo_utilizado,
        "duracion_recalculada_coincide": duracion_recalculada == duracion_optimizada,
        "seleccion_sin_repeticiones": len(etapas_aceleradas) == len(set(etapas_aceleradas)),
    }
    if not all(verificacion.values()):
        raise RuntimeError("la solución reconstruida no pasó la verificación")

    resultado = ResultadoParalelo(
        duracion_inicial=_numero_salida(duracion_inicial),
        duracion_optimizada=_numero_salida(duracion_optimizada),
        presupuesto_disponible=inst.presupuesto,
        presupuesto_utilizado=costo_recalculado,
        etapas_aceleradas=list(etapas_aceleradas),
        etapas=detalles_etapas,
        orden_topologico=orden,
        rutas_criticas_iniciales=rutas_iniciales,
        rutas_criticas_finales=rutas_finales,
        traza={
            "algoritmo": "enumeración exacta de subconjuntos y ruta crítica en orden topológico",
            "combinaciones_totales": combinaciones_totales,
            "combinaciones_factibles_evaluadas": evaluadas,
            "combinaciones_descartadas_por_presupuesto": descartadas_presupuesto,
            "verificacion": verificacion,
        },
    )
    return resultado
