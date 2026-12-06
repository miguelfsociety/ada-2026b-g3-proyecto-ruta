"""Optimización exacta conjunta de auditorías y aceleraciones en una cadena."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from math import isfinite

from .modelos import InstanciaPresupuestoConjunto

MAX_N_EXHAUSTIVA = 12
_ACCIONES = ((False, False), (True, False), (False, True), (True, True))


class PresupuestoConjuntoInfactible(ValueError):
    """No existe una selección que cubra todos los riesgos dentro del presupuesto."""


@dataclass
class ResultadoPresupuestoConjunto:
    auditorias: list[str]
    aceleraciones: list[str]
    ambas_acciones: list[str]
    riesgos_cubiertos: list[str]
    presupuesto_total: int
    presupuesto_utilizado: int
    reduccion_total: float
    duracion_normal: float
    duracion_resultante: float
    traza: dict = field(default_factory=dict)

    def como_dict(self) -> dict:
        return {
            "factible": True,
            "presupuesto_total": self.presupuesto_total,
            "presupuesto_utilizado": self.presupuesto_utilizado,
            "etapas_auditadas": self.auditorias,
            "etapas_aceleradas": self.aceleraciones,
            "etapas_con_ambas_acciones": self.ambas_acciones,
            "riesgos_cubiertos": self.riesgos_cubiertos,
            "reduccion_total": self.reduccion_total,
            "duracion_normal": self.duracion_normal,
            "duracion_resultante": self.duracion_resultante,
        }


def _preparar(inst: InstanciaPresupuestoConjunto) -> tuple[list[int], int]:
    if isinstance(inst.presupuesto, bool) or not isinstance(inst.presupuesto, int):
        raise ValueError("el presupuesto conjunto debe ser un entero >= 0")
    if inst.presupuesto < 0:
        raise ValueError("el presupuesto conjunto debe ser un entero >= 0")
    if inst.auditoria.costos_interacciones is None:
        raise ValueError("la instancia conjunta requiere un costo de auditoría por etapa")
    if len(inst.etapas) != inst.auditoria.n:
        raise ValueError("debe haber una interacción de auditoría por cada etapa")
    if len(inst.auditoria.costos_interacciones) != len(inst.etapas):
        raise ValueError("debe haber un costo de auditoría por cada etapa")

    mascaras = []
    union = 0
    for j, cobertura in enumerate(inst.auditoria.interacciones):
        mascara = 0
        for categoria in cobertura:
            if not 0 <= categoria < inst.auditoria.r:
                raise ValueError(f"categoría fuera de rango en la interacción {j + 1}")
            mascara |= 1 << categoria
        mascaras.append(mascara)
        union |= mascara

    for etapa, costo_auditoria in zip(inst.etapas, inst.auditoria.costos_interacciones):
        if isinstance(etapa.c, bool) or not isinstance(etapa.c, int) or etapa.c < 0:
            raise ValueError("los costos de aceleración deben ser enteros >= 0")
        if (isinstance(costo_auditoria, bool) or not isinstance(costo_auditoria, int)
                or costo_auditoria < 0):
            raise ValueError("los costos de auditoría conjunta deben ser enteros >= 0")
        if (not isfinite(etapa.t) or not isfinite(etapa.d)
                or etapa.t < 0 or etapa.d < 0 or etapa.d > etapa.t):
            raise ValueError("cada etapa debe cumplir 0 <= reducción <= duración finita")

    universo = (1 << inst.auditoria.r) - 1
    faltan = universo & ~union
    if faltan:
        nombres = [
            inst.auditoria.categorias[k]
            for k in range(inst.auditoria.r)
            if faltan >> k & 1
        ]
        raise PresupuestoConjuntoInfactible(
            f"no hay ninguna auditoría que cubra los riesgos {nombres}"
        )
    return mascaras, universo


def _resultado(
    inst: InstanciaPresupuestoConjunto,
    acciones: list[tuple[bool, bool]],
    presupuesto_utilizado: int,
    reduccion_total: float,
    traza: dict | None = None,
) -> ResultadoPresupuestoConjunto:
    etapas_auditadas = [
        etapa.nombre
        for etapa, (audita, _acelera) in zip(inst.etapas, acciones)
        if audita
    ]
    etapas_aceleradas = [
        etapa.nombre
        for etapa, (_audita, acelera) in zip(inst.etapas, acciones)
        if acelera
    ]
    ambas = [
        etapa.nombre
        for etapa, (audita, acelera) in zip(inst.etapas, acciones)
        if audita and acelera
    ]
    riesgos = sorted({
        inst.auditoria.categorias[k]
        for etapa_idx, (audita, _acelera) in enumerate(acciones)
        if audita
        for k in inst.auditoria.interacciones[etapa_idx]
    })
    duracion_normal = sum(etapa.t for etapa in inst.etapas)
    return ResultadoPresupuestoConjunto(
        auditorias=etapas_auditadas,
        aceleraciones=etapas_aceleradas,
        ambas_acciones=ambas,
        riesgos_cubiertos=riesgos,
        presupuesto_total=inst.presupuesto,
        presupuesto_utilizado=presupuesto_utilizado,
        reduccion_total=reduccion_total,
        duracion_normal=duracion_normal,
        duracion_resultante=duracion_normal - reduccion_total,
        traza=traza or {},
    )


def resolver(
    inst: InstanciaPresupuestoConjunto, registrar_traza: bool = False
) -> ResultadoPresupuestoConjunto:
    """Resuelve V2 por DP de máscara de riesgos y presupuesto, permitiendo ambas acciones."""
    mascaras, universo = _preparar(inst)
    n = len(inst.etapas)
    costos_auditoria = inst.auditoria.costos_interacciones
    if costos_auditoria is None:
        raise ValueError("la instancia conjunta requiere costos de auditoría")

    # Cada capa guarda (riesgos cubiertos, presupuesto usado) -> reducción máxima.
    valores: dict[tuple[int, int], float] = {(0, 0): 0.0}
    padres: list[dict[tuple[int, int], tuple[tuple[int, int], bool, bool]]] = []
    for i, etapa in enumerate(inst.etapas):
        siguiente: dict[tuple[int, int], float] = {}
        padres_capa: dict[tuple[int, int], tuple[tuple[int, int], bool, bool]] = {}
        for (mascara, usado), reduccion in valores.items():
            for audita, acelera in _ACCIONES:
                costo = (costos_auditoria[i] if audita else 0) + (etapa.c if acelera else 0)
                nuevo_presupuesto = usado + costo
                if nuevo_presupuesto > inst.presupuesto:
                    continue
                nueva_mascara = mascara | (mascaras[i] if audita else 0)
                nueva_reduccion = reduccion + (etapa.d if acelera else 0)
                estado = (nueva_mascara, nuevo_presupuesto)
                if nueva_reduccion > siguiente.get(estado, float("-inf")):
                    siguiente[estado] = nueva_reduccion
                    padres_capa[estado] = ((mascara, usado), audita, acelera)
        valores = siguiente
        padres.append(padres_capa)

    candidatos = [
        (reduccion, usado)
        for (mascara, usado), reduccion in valores.items()
        if mascara == universo
    ]
    if not candidatos:
        raise PresupuestoConjuntoInfactible(
            f"no se pueden cubrir todas las categorías con presupuesto {inst.presupuesto}"
        )
    mejor_reduccion, mejor_presupuesto = max(candidatos, key=lambda x: (x[0], -x[1]))
    estado = (universo, mejor_presupuesto)
    acciones_reconstruidas: list[tuple[bool, bool]] = []
    for padres_capa in reversed(padres):
        anterior, audita, acelera = padres_capa[estado]
        acciones_reconstruidas.append((audita, acelera))
        estado = anterior
    acciones_reconstruidas.reverse()

    mascara_final = 0
    gasto_verificado = 0
    reduccion_verificada = 0.0
    decisiones = []
    for i, (etapa, (audita, acelera)) in enumerate(zip(inst.etapas, acciones_reconstruidas)):
        nuevas = mascaras[i] & ~mascara_final if audita else 0
        mascara_final |= mascaras[i] if audita else 0
        costo_aud = costos_auditoria[i] if audita else 0
        costo_acel = etapa.c if acelera else 0
        gasto_verificado += costo_aud + costo_acel
        reduccion_verificada += etapa.d if acelera else 0
        decisiones.append({
            "etapa": etapa.nombre,
            "auditar": audita,
            "acelerar": acelera,
            "costo_auditoria": costo_aud,
            "costo_aceleracion": costo_acel,
            "riesgos_nuevos": [
                inst.auditoria.categorias[k]
                for k in range(inst.auditoria.r)
                if nuevas >> k & 1
            ],
            "reduccion": etapa.d if acelera else 0,
        })
    if (gasto_verificado != mejor_presupuesto or gasto_verificado > inst.presupuesto
            or mascara_final != universo or reduccion_verificada != mejor_reduccion):
        raise RuntimeError("la reconstrucción de la solución conjunta no pasó la verificación")

    resultado = _resultado(
        inst, acciones_reconstruidas, gasto_verificado, reduccion_verificada
    )
    if registrar_traza:
        resultado.traza = {
            "hipotesis_independencia": (
                "auditar y acelerar una misma etapa son acciones independientes; "
                "si se eligen ambas, se suman los costos"
            ),
            "cobertura_completa": mascara_final == universo,
            "presupuesto_respetado": gasto_verificado <= inst.presupuesto,
            "decisiones_por_etapa": decisiones,
        }
    return resultado


def exhaustiva(
    inst: InstanciaPresupuestoConjunto, max_n: int = MAX_N_EXHAUSTIVA
) -> ResultadoPresupuestoConjunto | None:
    """Enumeración de referencia de las cuatro combinaciones por etapa para n pequeño."""
    if len(inst.etapas) > max_n:
        return None
    mascaras, universo = _preparar(inst)
    costos_auditoria = inst.auditoria.costos_interacciones
    if costos_auditoria is None:
        raise ValueError("la instancia conjunta requiere costos de auditoría")

    mejor: tuple[float, int, list[tuple[bool, bool]]] | None = None
    for acciones in product(_ACCIONES, repeat=len(inst.etapas)):
        usado = 0
        mascara = 0
        reduccion = 0.0
        for i, (audita, acelera) in enumerate(acciones):
            usado += (costos_auditoria[i] if audita else 0)
            usado += (inst.etapas[i].c if acelera else 0)
            if usado > inst.presupuesto:
                break
            if audita:
                mascara |= mascaras[i]
            if acelera:
                reduccion += inst.etapas[i].d
        else:
            if mascara == universo and (
                mejor is None or reduccion > mejor[0]
                or (reduccion == mejor[0] and usado < mejor[1])
            ):
                mejor = (reduccion, usado, list(acciones))
    if mejor is None:
        raise PresupuestoConjuntoInfactible(
            f"no se pueden cubrir todas las categorías con presupuesto {inst.presupuesto}"
        )
    return _resultado(inst, mejor[2], mejor[1], mejor[0], {
        "metodo": "enumeración exhaustiva de 4^n decisiones",
        "cobertura_completa": True,
        "presupuesto_respetado": True,
    })
