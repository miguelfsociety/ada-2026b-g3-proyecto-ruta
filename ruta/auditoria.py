"""Parte 2 — Cobertura mínima de auditoría (Set Cover) y variante ponderada.

- `verificar_factibilidad`: comprueba que la unión de todas las interacciones
  cubre las r categorías, en O(n·r).
- `voraz`: en cada paso elige la interacción que cubre más categorías aún no
  cubiertas (empates: la de menor índice). Hace a lo sumo min(n, r) elecciones
  y cada una revisa las n interacciones: O(n·r·min(n, r)). Garantía clásica:
  usa a lo sumo H(d) veces el óptimo, con d = máx |S_j| y H(d) <= H_r
  (Johnson, 1974; Chvátal, 1979).
- Dos métodos exactos, exponenciales, que solo sirven para verificar el voraz:
  - `exacta_por_categorias`: programación dinámica sobre subconjuntos de
    categorías, Θ(n·2^r) tiempo y Θ(2^r) memoria; se usa si r <= MAX_R_EXACTA.
  - `exacta`: fuerza bruta sobre subconjuntos de interacciones por tamaño
    creciente, Θ(n·r·2^n) en el peor caso; se usa si r > MAX_R_EXACTA y
    n <= MAX_N_EXACTA.

Los conjuntos se representan como máscaras de bits (enteros de Python): el bit
k vale 1 si la interacción cubre la categoría k.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

from .modelos import InstanciaAuditoria

MAX_N_EXACTA = 20
MAX_R_EXACTA = 16

METODO_POR_CATEGORIAS = "programación dinámica sobre subconjuntos de categorías"
METODO_FUERZA_BRUTA = "fuerza bruta"


class AuditoriaInfactible(ValueError):
    pass


def _mascaras(inst: InstanciaAuditoria) -> list[int]:
    return [sum(1 << k for k in s) for s in inst.interacciones]


def _nombres_categorias(inst: InstanciaAuditoria, mascara: int) -> list[str]:
    return [inst.categorias[k] for k in range(inst.r) if mascara >> k & 1]


def armonico(d: int) -> float:
    return sum(1.0 / k for k in range(1, d + 1))


def verificar_factibilidad(inst: InstanciaAuditoria) -> tuple[bool, list[str]]:
    """Devuelve (factible, categorías que ninguna interacción cubre)."""
    union = 0
    for m in _mascaras(inst):
        union |= m
    universo = (1 << inst.r) - 1
    faltan = universo & ~union
    return faltan == 0, _nombres_categorias(inst, faltan)


def cubre_todo(inst: InstanciaAuditoria, seleccion: list[int]) -> bool:
    """`seleccion` usa índices desde 0."""
    m = _mascaras(inst)
    union = 0
    for j in seleccion:
        union |= m[j]
    return union == (1 << inst.r) - 1


@dataclass
class ResultadoAuditoria:
    seleccion: list[str]                  # nombres (o índices desde 1) de las interacciones
    tamano: int
    d: int
    cota_H_d: float
    traza: dict = field(default_factory=dict)

    def como_dict(self) -> dict:
        return {
            "interacciones_auditadas": self.seleccion,
            "numero_de_auditorias": self.tamano,
            "d_max_categorias_por_interaccion": self.d,
            "cota_H_d": round(self.cota_H_d, 6),
        }


def voraz(inst: InstanciaAuditoria, registrar_traza: bool = False) -> ResultadoAuditoria:
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")

    m = _mascaras(inst)
    no_cubiertas = (1 << inst.r) - 1
    elegidas: list[int] = []
    pasos = []
    while no_cubiertas:
        mejor_j, mejor_g = -1, 0
        for j in range(inst.n):
            g = (m[j] & no_cubiertas).bit_count()
            if g > mejor_g:
                mejor_j, mejor_g = j, g
        nuevas = m[mejor_j] & no_cubiertas
        no_cubiertas &= ~m[mejor_j]
        elegidas.append(mejor_j)
        if registrar_traza:
            pasos.append({
                "paso": len(elegidas),
                "interaccion": inst.nombres_interacciones[mejor_j],
                "categorias_nuevas": _nombres_categorias(inst, nuevas),
                "cantidad_nuevas": mejor_g,
                "categorias_restantes": no_cubiertas.bit_count(),
            })

    res = ResultadoAuditoria(
        seleccion=[inst.nombres_interacciones[j] for j in elegidas],
        tamano=len(elegidas), d=inst.d, cota_H_d=armonico(inst.d),
    )
    if registrar_traza:
        res.traza = {
            "factibilidad_verificada": True,
            "elecciones": pasos,
            "verificacion": {"cubre_todas_las_categorias": cubre_todo(inst, elegidas)},
        }
    return res


def exacta(inst: InstanciaAuditoria, max_n: int = MAX_N_EXACTA) -> list[int] | None:
    """Auditoría mínima por fuerza bruta (índices desde 0), o None si n > max_n.

    Recorre los subconjuntos por tamaño creciente y se detiene en el primer
    tamaño que cubre; en el peor caso revisa los 2^n subconjuntos.
    """
    if inst.n > max_n:
        return None
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")
    m = _mascaras(inst)
    universo = (1 << inst.r) - 1
    for k in range(inst.n + 1):
        for combo in combinations(range(inst.n), k):
            union = 0
            for j in combo:
                union |= m[j]
            if union == universo:
                return list(combo)
    return None  # inalcanzable si la instancia es factible


def exacta_por_categorias(inst: InstanciaAuditoria, max_r: int = MAX_R_EXACTA) -> list[int] | None:
    """Auditoría mínima por programación dinámica sobre subconjuntos de categorías.

    Devuelve los índices (desde 0, en orden creciente) de una auditoría mínima,
    o None si r > max_r.

    OPT[m] es el menor número de interacciones cuya unión es exactamente la
    máscara m (infinito si ninguna selección la produce). Con OPT[∅] = 0, se
    recorren las máscaras en orden creciente y, desde cada estado alcanzado,
    se prueba agregar cada interacción j, que lleva al estado m | S_j. Como
    m | S_j >= m, cuando se procesa un estado su valor ya es definitivo. Toda
    auditoría factible, tomada en cualquier orden, es un camino de ∅ a U, así
    que OPT[U] es el óptimo. Hay 2^r estados y n transiciones por estado:
    Θ(n·2^r) tiempo y Θ(2^r) memoria. Con pocas categorías calcula el óptimo
    para cualquier número de interacciones.
    """
    if inst.r > max_r:
        return None
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")
    m = _mascaras(inst)
    universo = (1 << inst.r) - 1
    infinito = inst.n + 1
    opt = [infinito] * (universo + 1)
    previo = [-1] * (universo + 1)       # estado anterior en el camino óptimo
    agregada = [-1] * (universo + 1)     # interacción que llevó a este estado
    opt[0] = 0
    for estado in range(universo + 1):
        k = opt[estado]
        if k == infinito:                # estado no alcanzado
            continue
        for j, mj in enumerate(m):
            nuevo = estado | mj
            if k + 1 < opt[nuevo]:
                opt[nuevo], previo[nuevo], agregada[nuevo] = k + 1, estado, j
    seleccion = []
    estado = universo
    while estado:
        seleccion.append(agregada[estado])
        estado = previo[estado]
    return sorted(seleccion)


def optimo_exacto(inst: InstanciaAuditoria, max_r: int = MAX_R_EXACTA,
                  max_n: int = MAX_N_EXACTA) -> tuple[list[int] | None, str]:
    """Elige el método exacto viable para la instancia.

    Devuelve (selección óptima con índices desde 0, método usado), o
    (None, motivo) si ninguno de los dos métodos es viable. Un límite
    negativo desactiva el método correspondiente.
    """
    if 0 <= max_r and inst.r <= max_r:
        return exacta_por_categorias(inst, max_r=max_r), METODO_POR_CATEGORIAS
    if 0 <= max_n and inst.n <= max_n:
        return exacta(inst, max_n=max_n), METODO_FUERZA_BRUTA
    motivo_r = "desactivado" if max_r < 0 else f"r = {inst.r} > {max_r}"
    motivo_n = "desactivado" if max_n < 0 else f"n = {inst.n} > {max_n}"
    return None, f"omitida (por categorías: {motivo_r}; fuerza bruta: {motivo_n})"


# ================================================================ Variante 1
# Cobertura ponderada: cada interacción j cuesta c_j >= 0 y cada categoría k
# tiene importancia w_k >= 1 (entera). Se busca la auditoría de COSTO mínimo
# que cubra las r categorías.
#
# Voraz de Chvátal adaptado: en cada paso elige la interacción con menor
# "precio por unidad de importancia nueva", c_j / w(S_j ∩ U), donde U son las
# categorías sin cubrir y w(X) la suma de importancias de X.
#
# Cota adaptada. Si cada categoría k se reemplaza por w_k copias que siempre se
# cubren juntas, se obtiene una instancia ponderada por costo (sin importancias)
# con universo de tamaño W = sum w_k, con el mismo óptimo y en la que el voraz
# de Chvátal hace exactamente las mismas elecciones que este. Por el teorema de
# Chvátal (1979):
#     costo(voraz) <= H(d_w) · OPT,   d_w = máx_j w(S_j) <= W.
# Con todas las importancias en 1 queda H(d) <= H_r, la cota de la solución
# base; las importancias solo cambian el argumento de H (H_r pasa a ser H_W).

METODO_POND_POR_CATEGORIAS = "programación dinámica de costo mínimo sobre subconjuntos de categorías"
METODO_POND_FUERZA_BRUTA = "fuerza bruta de costo mínimo"


@dataclass
class ResultadoAuditoriaPonderada:
    seleccion: list[str]
    indices: list[int]                    # índices desde 0, en el orden de elección
    costo: int
    d_ponderado: int
    cota_H: float
    traza: dict = field(default_factory=dict)

    def como_dict(self) -> dict:
        return {
            "interacciones_auditadas": self.seleccion,
            "numero_de_auditorias": len(self.indices),
            "costo_total": self.costo,
            "d_ponderado_max_importancia_por_interaccion": self.d_ponderado,
            "cota_H_d_ponderado": round(self.cota_H, 6),
        }


def _peso(mascara: int, w: list[int]) -> int:
    """Suma de importancias de las categorías de la máscara; recorre solo sus bits (<= r)."""
    total = 0
    while mascara:
        bajo = mascara & -mascara
        total += w[bajo.bit_length() - 1]
        mascara ^= bajo
    return total


def costo_de(inst: InstanciaAuditoria, seleccion: list[int]) -> int:
    return sum(inst.costos[j] for j in seleccion)


def voraz_ponderado(inst: InstanciaAuditoria, registrar_traza: bool = False) -> ResultadoAuditoriaPonderada:
    """Voraz de Chvátal con importancias. O(n·r·mín(n, r)).

    Hace a lo sumo mín(n, r) elecciones (cada una cubre al menos una categoría
    nueva y ninguna interacción se elige dos veces) y cada elección revisa las n
    interacciones calculando w(S_j ∩ U) en O(r). Las razones se comparan con
    productos cruzados (c_a·w_b < c_b·w_a), sin errores de redondeo. Empates:
    la de menor índice.
    """
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")
    m = _mascaras(inst)
    w = inst.importancias
    no_cubiertas = (1 << inst.r) - 1
    elegidas: list[int] = []
    pasos = []
    acumulado = 0
    while no_cubiertas:
        mejor_j, mejor_c, mejor_w = -1, 0, 0
        for j in range(inst.n):
            nuevas = m[j] & no_cubiertas
            if not nuevas:
                continue
            wj = _peso(nuevas, w)
            cj = inst.costos[j]
            if mejor_j < 0 or cj * mejor_w < mejor_c * wj:
                mejor_j, mejor_c, mejor_w = j, cj, wj
        nuevas = m[mejor_j] & no_cubiertas
        no_cubiertas &= ~m[mejor_j]
        elegidas.append(mejor_j)
        acumulado += mejor_c
        if registrar_traza:
            pasos.append({
                "paso": len(elegidas),
                "interaccion": inst.nombres_interacciones[mejor_j],
                "costo": mejor_c,
                "costo_acumulado": acumulado,
                "categorias_nuevas": _nombres_categorias(inst, nuevas),
                "importancia_nueva": mejor_w,
                "costo_por_importancia": round(mejor_c / mejor_w, 6),
                "categorias_restantes": no_cubiertas.bit_count(),
            })

    res = ResultadoAuditoriaPonderada(
        seleccion=[inst.nombres_interacciones[j] for j in elegidas], indices=elegidas,
        costo=costo_de(inst, elegidas), d_ponderado=inst.d_ponderado,
        cota_H=armonico(inst.d_ponderado),
    )
    if registrar_traza:
        res.traza = {
            "factibilidad_verificada": True,
            "elecciones": pasos,
            "cota": {
                "d_ponderado": inst.d_ponderado,
                "H_d_ponderado": round(armonico(inst.d_ponderado), 6),
                "W_importancia_total": inst.importancia_total,
                "H_W": round(armonico(inst.importancia_total), 6),
            },
            "verificacion": {"cubre_todas_las_categorias": cubre_todo(inst, elegidas)},
        }
    return res


def exacta_ponderada_por_categorias(inst: InstanciaAuditoria,
                                    max_r: int = MAX_R_EXACTA) -> list[int] | None:
    """Auditoría de costo mínimo por programación dinámica sobre máscaras.

    COSTO[m] es el menor costo de una selección cuya unión es exactamente la
    máscara m. Igual que en `exacta_por_categorias`, toda transición va de m a
    m | S_j >= m, así que al procesar un estado su valor ya es definitivo (los
    costos son >= 0). Θ(n·2^r) tiempo y Θ(2^r) memoria. Devuelve los índices
    (desde 0, en orden creciente) o None si r > max_r.
    """
    if inst.r > max_r:
        return None
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")
    m = _mascaras(inst)
    c = inst.costos
    universo = (1 << inst.r) - 1
    infinito = sum(c) + 1
    costo = [infinito] * (universo + 1)
    previo = [-1] * (universo + 1)
    agregada = [-1] * (universo + 1)
    costo[0] = 0
    for estado in range(universo + 1):
        k = costo[estado]
        if k == infinito:
            continue
        for j, mj in enumerate(m):
            nuevo = estado | mj
            if nuevo != estado and k + c[j] < costo[nuevo]:
                costo[nuevo], previo[nuevo], agregada[nuevo] = k + c[j], estado, j
    seleccion = []
    estado = universo
    while estado:
        seleccion.append(agregada[estado])
        estado = previo[estado]
    return sorted(seleccion)


def exacta_ponderada(inst: InstanciaAuditoria, max_n: int = MAX_N_EXACTA) -> list[int] | None:
    """Auditoría de costo mínimo por fuerza bruta sobre los 2^n subconjuntos.

    Para cada subconjunto calcula la unión y el costo en O(n): Θ(n·2^n).
    Devuelve índices desde 0 o None si n > max_n.
    """
    if inst.n > max_n:
        return None
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")
    m = _mascaras(inst)
    universo = (1 << inst.r) - 1
    mejor_costo, mejor = None, None
    for sub in range(1 << inst.n):
        union, costo = 0, 0
        for j in range(inst.n):
            if sub >> j & 1:
                union |= m[j]
                costo += inst.costos[j]
        if union == universo and (mejor_costo is None or costo < mejor_costo):
            mejor_costo, mejor = costo, sub
    if mejor is None:
        return None
    return [j for j in range(inst.n) if mejor >> j & 1]


def optimo_exacto_ponderado(inst: InstanciaAuditoria, max_r: int = MAX_R_EXACTA,
                            max_n: int = MAX_N_EXACTA) -> tuple[list[int] | None, str]:
    """Igual que `optimo_exacto`, pero minimizando el costo total."""
    if 0 <= max_r and inst.r <= max_r:
        return exacta_ponderada_por_categorias(inst, max_r=max_r), METODO_POND_POR_CATEGORIAS
    if 0 <= max_n and inst.n <= max_n:
        return exacta_ponderada(inst, max_n=max_n), METODO_POND_FUERZA_BRUTA
    motivo_r = "desactivado" if max_r < 0 else f"r = {inst.r} > {max_r}"
    motivo_n = "desactivado" if max_n < 0 else f"n = {inst.n} > {max_n}"
    return None, f"omitida (por categorías: {motivo_r}; fuerza bruta: {motivo_n})"
