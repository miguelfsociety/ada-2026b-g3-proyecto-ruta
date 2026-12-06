"""Parte 2 — Cobertura mínima de auditoría (Set Cover).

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


@dataclass
class ResultadoAuditoriaPonderada:
    seleccion: list[str]
    tamano: int
    costo_total: int | float
    traza: dict = field(default_factory=dict)

    def como_dict(self) -> dict:
        return {
            "interacciones_auditadas": self.seleccion,
            "numero_de_auditorias": self.tamano,
            "costo_total": self.costo_total,
            "cubre_todas_las_categorias": True,
        }


@dataclass
class ResultadoAuditoriaPorImportancia:
    seleccion: list[str]
    tamano: int
    importancia_cubierta: int
    importancia_total: int
    d_w: int
    cota_H_d_w: float
    traza: dict = field(default_factory=dict)

    def como_dict(self) -> dict:
        return {
            "interacciones_auditadas": self.seleccion,
            "numero_de_auditorias": self.tamano,
            "importancia_cubierta": self.importancia_cubierta,
            "importancia_total": self.importancia_total,
            "d_w": self.d_w,
            "cota_H_d_w": round(self.cota_H_d_w, 6),
            "cubre_todas_las_categorias": True,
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


def _costos(inst: InstanciaAuditoria) -> list[int | float]:
    if inst.costos_interacciones is None:
        raise ValueError("la instancia no contiene costos de auditoría por interacción")
    return inst.costos_interacciones


def voraz_ponderada(
    inst: InstanciaAuditoria, registrar_traza: bool = False
) -> ResultadoAuditoriaPonderada:
    """Cubre todas las categorías eligiendo menor costo por cobertura marginal."""
    costos = _costos(inst)
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")

    mascaras = _mascaras(inst)
    no_cubiertas = (1 << inst.r) - 1
    elegidas: list[int] = []
    pasos = []
    costo_total: int | float = 0
    while no_cubiertas:
        mejor_j, mejor_ratio = -1, float("inf")
        for j, mascara in enumerate(mascaras):
            nuevas = (mascara & no_cubiertas).bit_count()
            if not nuevas:
                continue
            ratio = costos[j] / nuevas
            if ratio < mejor_ratio:
                mejor_j, mejor_ratio = j, ratio
        if mejor_j < 0:
            raise AuditoriaInfactible(
                f"no se pueden cubrir las categorías restantes "
                f"{_nombres_categorias(inst, no_cubiertas)}"
            )
        nuevas_mascara = mascaras[mejor_j] & no_cubiertas
        nuevas = _nombres_categorias(inst, nuevas_mascara)
        no_cubiertas &= ~mascaras[mejor_j]
        elegidas.append(mejor_j)
        costo_total += costos[mejor_j]
        if registrar_traza:
            pasos.append({
                "paso": len(elegidas),
                "interaccion": inst.nombres_interacciones[mejor_j],
                "categorias_nuevas": nuevas,
                "cantidad_nuevas": len(nuevas),
                "costo": costos[mejor_j],
                "costo_por_categoria_nueva": mejor_ratio,
                "categorias_restantes": no_cubiertas.bit_count(),
            })

    resultado = ResultadoAuditoriaPonderada(
        seleccion=[inst.nombres_interacciones[j] for j in elegidas],
        tamano=len(elegidas),
        costo_total=costo_total,
    )
    if registrar_traza:
        resultado.traza = {
            "factibilidad_verificada": True,
            "criterio": "minimizar costo_auditoria / categorías nuevas",
            "elecciones": pasos,
            "verificacion": {
                "cubre_todas_las_categorias": cubre_todo(inst, elegidas),
                "costo_total": costo_total,
            },
        }
    return resultado


def d_ponderado(inst: InstanciaAuditoria) -> int:
    """Máxima suma de importancias cubierta por una sola interacción."""
    importancias = inst.importancias_categorias
    if importancias is None:
        raise ValueError("la instancia no contiene importancias para todas las categorías")
    return max(
        (sum(importancias[k] for k in categorias) for categorias in inst.interacciones),
        default=0,
    )


def voraz_ponderada_por_importancia(
    inst: InstanciaAuditoria, registrar_traza: bool = False
) -> ResultadoAuditoriaPorImportancia:
    """Cubre todas las categorías maximizando la importancia nueva por elección.

    Los empates se resuelven por el índice menor de la interacción. Para
    importancias enteras positivas, la garantía es H_{d_w}, obtenida al
    expandir cada categoría en tantas copias como indique su importancia.
    """
    importancias = inst.importancias_categorias
    if importancias is None or len(importancias) != inst.r:
        raise ValueError("la instancia requiere una importancia por cada categoría")
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")

    mascaras = _mascaras(inst)
    no_cubiertas = (1 << inst.r) - 1
    elegidas: list[int] = []
    pasos = []
    importancia_cubierta = 0
    while no_cubiertas:
        mejor_j, mejor_ganancia = -1, 0
        for j, mascara in enumerate(mascaras):
            nuevas = mascara & no_cubiertas
            ganancia = sum(
                importancias[k] for k in range(inst.r) if nuevas >> k & 1
            )
            if ganancia > mejor_ganancia:
                mejor_j, mejor_ganancia = j, ganancia
        if mejor_j < 0:
            raise AuditoriaInfactible(
                f"no se pueden cubrir las categorías restantes "
                f"{_nombres_categorias(inst, no_cubiertas)}"
            )

        nuevas_mascara = mascaras[mejor_j] & no_cubiertas
        nuevas = _nombres_categorias(inst, nuevas_mascara)
        no_cubiertas &= ~mascaras[mejor_j]
        elegidas.append(mejor_j)
        importancia_cubierta += mejor_ganancia
        if registrar_traza:
            pasos.append({
                "paso": len(elegidas),
                "interaccion": inst.nombres_interacciones[mejor_j],
                "categorias_nuevas": nuevas,
                "importancia_nueva": mejor_ganancia,
                "importancia_restante": sum(
                    importancias[k] for k in range(inst.r) if no_cubiertas >> k & 1
                ),
            })

    d_w = d_ponderado(inst)
    importancia_total = sum(importancias)
    resultado = ResultadoAuditoriaPorImportancia(
        seleccion=[inst.nombres_interacciones[j] for j in elegidas],
        tamano=len(elegidas),
        importancia_cubierta=importancia_cubierta,
        importancia_total=importancia_total,
        d_w=d_w,
        cota_H_d_w=armonico(d_w),
    )
    if registrar_traza:
        resultado.traza = {
            "hipotesis_modelado": (
                "todas las categorías deben cubrirse y se minimiza el número "
                "de interacciones; la importancia pondera la ganancia voraz"
            ),
            "desempate": "índice menor de interacción",
            "factibilidad_verificada": True,
            "cobertura_completa": cubre_todo(inst, elegidas),
            "verificacion": {
                "cubre_todas_las_categorias": cubre_todo(inst, elegidas),
                "importancia_cubierta": importancia_cubierta,
                "importancia_total": importancia_total,
            },
            "importancia_cubierta": importancia_cubierta,
            "importancia_total": importancia_total,
            "d_w": d_w,
            "cota_aproximacion": f"H_{d_w}",
            "elecciones": pasos,
        }
    return resultado


def exacta_ponderada(
    inst: InstanciaAuditoria, max_r: int = MAX_R_EXACTA
) -> ResultadoAuditoriaPonderada | None:
    """Costo mínimo exacto por DP de máscaras; devuelve None si r supera el límite."""
    costos = _costos(inst)
    if inst.r > max_r:
        return None
    factible, faltan = verificar_factibilidad(inst)
    if not factible:
        raise AuditoriaInfactible(f"ninguna interacción cubre las categorías {faltan}")

    mascaras = _mascaras(inst)
    universo = (1 << inst.r) - 1
    infinito = float("inf")
    optimo: list[int | float] = [infinito] * (universo + 1)
    previo = [-1] * (universo + 1)
    agregada = [-1] * (universo + 1)
    optimo[0] = 0
    for estado in range(universo + 1):
        if optimo[estado] == infinito:
            continue
        for j, mascara in enumerate(mascaras):
            nuevo = estado | mascara
            if nuevo == estado:
                continue
            costo = optimo[estado] + costos[j]
            if costo < optimo[nuevo]:
                optimo[nuevo] = costo
                previo[nuevo] = estado
                agregada[nuevo] = j

    seleccion: list[int] = []
    estado = universo
    while estado:
        j = agregada[estado]
        if j < 0:
            raise RuntimeError("no se pudo reconstruir la cobertura óptima")
        seleccion.append(j)
        estado = previo[estado]
    seleccion.reverse()
    return ResultadoAuditoriaPonderada(
        seleccion=[inst.nombres_interacciones[j] for j in seleccion],
        tamano=len(seleccion),
        costo_total=optimo[universo],
        traza={"metodo": METODO_POR_CATEGORIAS, "cubre_todas_las_categorias": True},
    )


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
    """Auditoría mínima por cantidad, mediante DP sobre máscaras de categorías.

    Devuelve los índices (desde 0, en orden creciente) de una auditoría mínima,
    o None si r > max_r. Las importancias no cambian este óptimo mientras se
    exija cubrir todas las categorías; solo afectan el orden voraz de V1.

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
