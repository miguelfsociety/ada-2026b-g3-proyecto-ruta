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

Versión aproximada (polinomial en la parte de auditoría): el voraz ponderado
de cobertura (costo C_v <= H(d_w)·C*) y luego la misma aceleración con
B - C_v. Como C_v >= C*, a la aceleración le queda igual o menos presupuesto:
la diferencia de duración mide lo que cuesta usar el voraz.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import aceleracion, auditoria, grafo
from .modelos import InstanciaAceleracion, InstanciaAuditoria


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
