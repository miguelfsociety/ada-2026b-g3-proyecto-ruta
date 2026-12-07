"""Variante 2 — Presupuesto conjunto para acelerar y auditar.

Con un solo presupuesto B hay que decidir a la vez qué etapas acelerar (A) y
qué interacciones auditar (S), con costo(A) + costo(S) <= B, de modo que S
cubra las r categorías y la duración del flujo sea mínima.

Descomposición exacta. Sea K(b) la mayor reducción (o, en un DAG, la menor
duración) que se logra acelerando con presupuesto a lo sumo b. K es monótona:
con más presupuesto se puede repetir la misma elección. Toda solución factible
(A, S) cumple costo(A) <= B - costo(S) <= B - C*, donde C* es el costo de la
cobertura mínima, así que su duración no es mejor que la de K(B - C*). Y la
pareja (cobertura mínima, aceleración óptima con B - C*) es factible y la
alcanza. Por lo tanto el problema conjunto se resuelve exactamente:
    1. cobertura de costo mínimo C* (exacta, Θ(n·2^r) por categorías);
    2. aceleración óptima con B - C* (mochila Θ(n·B) en una cadena;
       serie-paralelo o fuerza bruta en un DAG).
Si C* > B no hay solución: ni siquiera alcanza para auditar.

Hipótesis de modelado (explícita, adoptada por el equipo): auditar una etapa y
acelerarla son acciones independientes. Una misma etapa puede auditarse y
acelerarse a la vez; sus costos se suman y ninguna cambia el efecto de la otra
(la auditoría no alarga la etapa ni la aceleración cambia lo que cubre).

Verificación independiente (`verificar_por_enumeracion`, solo para instancias
pequeñas): revisa todas las auditorías que cubren y todas las aceleraciones,
sin usar la descomposición ni la mochila, y confirma el mismo óptimo.

Versión aproximada (polinomial en la parte de auditoría): el voraz ponderado
de cobertura (costo C_v <= H(d_w)·C*) y luego la misma aceleración con
B - C_v. Como C_v >= C*, a la aceleración le queda igual o menos presupuesto:
la diferencia de duración mide lo que cuesta usar el voraz.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import aceleracion, auditoria, grafo
from .modelos import InstanciaAceleracion, InstanciaAuditoria

HIPOTESIS = ("auditar y acelerar una misma etapa son acciones independientes: pueden "
             "elegirse ambas, sus costos se suman y ninguna cambia el efecto de la otra")
MAX_N_VERIFICACION = 16


@dataclass
class PlanConjunto:
    metodo_auditoria: str
    auditadas: list[str]
    costo_auditoria: int
    presupuesto_aceleracion: int | None    # None si la auditoría no cabe en B
    metodo_aceleracion: str = ""
    aceleradas: list[str] = field(default_factory=list)
    costo_aceleracion: int = 0
    duracion_normal: float = 0
    duracion_minima: float | None = None
    traza: dict = field(default_factory=dict)

    @property
    def factible(self) -> bool:
        return self.presupuesto_aceleracion is not None

    def como_dict(self, B: int) -> dict:
        salida = {
            "metodo_auditoria": self.metodo_auditoria,
            "interacciones_auditadas": self.auditadas,
            "costo_auditoria": self.costo_auditoria,
            "factible": self.factible,
        }
        if not self.factible:
            return salida | {"motivo": f"la auditoría cuesta {self.costo_auditoria} > B = {B}"}
        return salida | {
            "presupuesto_para_acelerar": self.presupuesto_aceleracion,
            "metodo_aceleracion": self.metodo_aceleracion,
            "etapas_aceleradas_id": self.aceleradas,
            "costo_aceleracion": self.costo_aceleracion,
            "costo_total": self.costo_auditoria + self.costo_aceleracion,
            "duracion_normal": self.duracion_normal,
            "duracion_minima": self.duracion_minima,
        }


def _nombres(inst: InstanciaAceleracion, indices) -> list[str]:
    return [inst.etapas[i].nombre or str(i + 1) for i in indices]


def acelerar(flujo: InstanciaAceleracion, presupuesto: int, exacto: bool = True,
             max_n_dag: int = grafo.MAX_N_EXACTA_DAG, registrar_traza: bool = False) -> dict:
    """Aceleración con un presupuesto dado: mochila si es cadena; DAG si no.

    Devuelve un diccionario con método, etapas, costo, duraciones y traza.
    `exacto=False` en un DAG usa el voraz sobre la ruta crítica.
    """
    inst = flujo.con_presupuesto(presupuesto)
    if inst.es_cadena:
        res = aceleracion.resolver(inst, registrar_traza=registrar_traza)
        return {"metodo": "programación dinámica (Mochila 0/1)",
                "aceleradas": res.ids_etapas_aceleradas or [str(i) for i in res.etapas_aceleradas],
                "costo": res.costo, "duracion_normal": res.duracion_normal,
                "duracion_minima": res.duracion_minima,
                "traza": {"decisiones_reconstruccion": res.traza.get("decisiones_reconstruccion", [])}
                if registrar_traza else {}}
    base = grafo.ruta_mas_larga(inst).duracion
    sol = None
    if exacto:
        sol, metodo = grafo.exacta(inst, max_n_dag, registrar_traza)
    if sol is None:
        sol = grafo.voraz_ruta_critica(inst, registrar_traza)
    return {"metodo": sol.metodo, "aceleradas": _nombres(inst, sol.aceleradas), "costo": sol.costo,
            "duracion_normal": base, "duracion_minima": sol.duracion, "traza": sol.traza}


def _plan(flujo: InstanciaAceleracion, aud: InstanciaAuditoria, B: int, seleccion: list[int],
          metodo_aud: str, exacto: bool, max_n_dag: int, registrar_traza: bool) -> PlanConjunto:
    costo_aud = auditoria.costo_de(aud, seleccion)
    plan = PlanConjunto(metodo_aud, [aud.nombres_interacciones[j] for j in seleccion], costo_aud,
                        B - costo_aud if costo_aud <= B else None)
    if not plan.factible:
        return plan
    a = acelerar(flujo, plan.presupuesto_aceleracion, exacto, max_n_dag, registrar_traza)
    plan.metodo_aceleracion, plan.aceleradas, plan.costo_aceleracion = a["metodo"], a["aceleradas"], a["costo"]
    plan.duracion_normal, plan.duracion_minima = a["duracion_normal"], a["duracion_minima"]
    plan.traza = a["traza"]
    return plan


def exacto(flujo: InstanciaAceleracion, aud: InstanciaAuditoria, B: int,
           max_r: int = auditoria.MAX_R_EXACTA, max_n: int = auditoria.MAX_N_EXACTA,
           max_n_dag: int = grafo.MAX_N_EXACTA_DAG, registrar_traza: bool = False) -> PlanConjunto | None:
    """Cobertura de costo mínimo + aceleración óptima con lo que sobra. None si no hay método exacto viable."""
    seleccion, metodo = auditoria.optimo_exacto_ponderado(aud, max_r=max_r, max_n=max_n)
    if seleccion is None:
        return None
    return _plan(flujo, aud, B, seleccion, metodo, True, max_n_dag, registrar_traza)


def aproximado(flujo: InstanciaAceleracion, aud: InstanciaAuditoria, B: int,
               max_n_dag: int = grafo.MAX_N_EXACTA_DAG, registrar_traza: bool = False) -> PlanConjunto:
    """Voraz ponderado de cobertura + aceleración óptima con lo que sobra."""
    voraz = auditoria.voraz_ponderado(aud)
    return _plan(flujo, aud, B, voraz.indices, "voraz ponderado (Chvátal)", True, max_n_dag, registrar_traza)


MAX_FILA_TRAZA = 500


def perdida_por_ultima_fila(flujo: InstanciaAceleracion, aud: InstanciaAuditoria, B: int,
                            costo_minimo: int, costo_voraz: int) -> dict | None:
    """Reducción de tiempo que se pierde si la cobertura la hace el voraz, leída de DP[n][·].

    Con una sola tabla de la mochila con presupuesto B - a* (a* = costo de la
    cobertura mínima), su última fila K(b) = DP[n][b] da la mejor reducción
    para todo b <= B - a*. Como el voraz cuesta a_v >= a*, a la mochila le
    quedan B - a_v <= B - a* y la pérdida es K(B - a*) - K(B - a_v), sin
    resolver otra mochila. Además, por la cota a_v <= H(d)·a* (Chvátal; con
    importancias es H(d_w)), la pérdida nunca supera K(B - a*) - K(B - ⌊H(d)·a*⌋):
    eso es lo que garantiza la teoría antes de correr el voraz.
    Θ(n·B) tiempo y Θ(B) memoria. None si el flujo no es una cadena o a* > B.
    """
    if not flujo.es_cadena or costo_minimo > B:
        return None
    b_exacto, b_voraz = B - costo_minimo, B - costo_voraz
    fila = aceleracion.ultima_fila(flujo, b_exacto)
    H = auditoria.armonico(aud.d_ponderado)
    ponderada = any(w != 1 for w in aud.importancias)
    cota = H * costo_minimo
    b_peor = B - math.floor(cota + 1e-9)
    salida = {
        "fila_DP_n": fila if len(fila) <= MAX_FILA_TRAZA else "omitida por tamaño",
        "cota_usada": "H(d_w)" if ponderada else "H(d)",
        "H": round(H, 6),
        "costo_cobertura_minima": costo_minimo,
        "costo_cobertura_voraz": costo_voraz,
        "cota_costo_voraz": round(cota, 6),
        "presupuesto_mochila_exacto": b_exacto,
        "reduccion_exacta": fila[b_exacto],
    }
    if b_voraz < 0:
        return salida | {"presupuesto_mochila_voraz": b_voraz,
                         "reduccion_voraz": None, "reduccion_perdida": None,
                         "nota": "la auditoría voraz no cabe en B"}
    salida |= {"presupuesto_mochila_voraz": b_voraz, "reduccion_voraz": fila[b_voraz],
               "reduccion_perdida": fila[b_exacto] - fila[b_voraz]}
    if b_peor >= 0:
        salida["perdida_maxima_segun_cota"] = fila[b_exacto] - fila[min(b_peor, b_exacto)]
    else:
        salida["perdida_maxima_segun_cota"] = "la cota permite que la auditoría voraz no quepa en B"
    return salida


def _etapa_de(nombre_candidata: str) -> str:
    """'E01:parcial' -> 'E01' (las candidatas del formato docente llevan el id de su etapa)."""
    return nombre_candidata.split(":", 1)[0]


def decisiones_por_etapa(flujo: InstanciaAceleracion, aud: InstanciaAuditoria,
                         plan: PlanConjunto) -> list[dict] | None:
    """Tabla etapa por etapa: qué se audita, qué se acelera, costos y riesgos nuevos.

    Solo aplica si cada candidata de auditoría pertenece a una etapa del flujo
    (formato de la docente); si no, devuelve None.
    """
    ids = [e.nombre for e in flujo.etapas]
    if not all(ids) or not all(_etapa_de(c) in ids for c in aud.nombres_interacciones):
        return None
    indice = {c: j for j, c in enumerate(aud.nombres_interacciones)}
    aceleradas = set(plan.aceleradas)
    cubiertas: set[int] = set()
    filas = []
    for e in flujo.etapas:
        audita = [c for c in plan.auditadas if _etapa_de(c) == e.nombre]
        nuevas: set[int] = set()
        for c in audita:
            nuevas |= aud.interacciones[indice[c]] - cubiertas
        cubiertas |= nuevas
        acelera = e.nombre in aceleradas
        filas.append({
            "etapa": e.nombre,
            "auditar": ", ".join(audita) if audita else "",
            "acelerar": acelera,
            "costo_auditoria": sum(aud.costos[indice[c]] for c in audita),
            "costo_aceleracion": e.c if acelera else 0,
            "riesgos_nuevos": [aud.categorias[k] for k in sorted(nuevas)],
            "reduccion": e.d if acelera else 0,
        })
    return filas


def verificar_por_enumeracion(flujo: InstanciaAceleracion, aud: InstanciaAuditoria, B: int,
                              max_n: int = MAX_N_VERIFICACION) -> dict | None:
    """Óptimo conjunto por enumeración, independiente de la descomposición.

    Una pareja (S, A) es factible si S cubre las r categorías y
    costo(S) + costo(A) <= B. Se enumeran las 2^n_aud selecciones de auditoría
    (se guarda la más barata que cubre: para cada A basta con ella) y las 2^n
    aceleraciones, calculando la duración de cada una con la ruta más larga.
    Θ(2^n_aud·n_aud + 2^n·(n + m)). None si alguna de las dos partes supera max_n.
    """
    if aud.n > max_n or flujo.n > max_n:
        return None
    universo = frozenset(range(aud.r))
    cobertura_minima = None
    for S in range(1 << aud.n):
        cubre: set[int] = set()
        costo = 0
        for j in range(aud.n):
            if S >> j & 1:
                cubre |= aud.interacciones[j]
                costo += aud.costos[j]
        if cubre >= universo and (cobertura_minima is None or costo < cobertura_minima):
            cobertura_minima = costo
    if cobertura_minima is None or cobertura_minima > B:
        return {"metodo": "enumeración de auditorías y aceleraciones", "factible": False}
    est = grafo.estructura(flujo)
    mejor = None
    for A in range(1 << flujo.n):
        sel = {i for i in range(flujo.n) if A >> i & 1}
        if sum(flujo.etapas[i].c for i in sel) + cobertura_minima <= B:
            L = grafo.ruta_mas_larga(flujo, sel, est).duracion
            mejor = L if mejor is None else min(mejor, L)
    return {"metodo": "enumeración de auditorías y aceleraciones", "factible": True,
            "auditorias_enumeradas": 1 << aud.n, "aceleraciones_enumeradas": 1 << flujo.n,
            "duracion_optima": mejor}
