"""Variante 3 — Etapas en paralelo: el flujo es un grafo acíclico dirigido (DAG).

Con etapas en paralelo la duración del flujo ya no es la suma de todas las
etapas sino la longitud de la RUTA CRÍTICA, la ruta más larga del DAG (cada
etapa pesa su duración, normal o acelerada). Por eso primero se calcula la ruta
más larga y después se decide qué acelerar:

1. `ruta_mas_larga`: programación dinámica sobre el orden topológico (método de
   la ruta crítica); `rutas_criticas` lista además todas las rutas empatadas. Ida: ES[v] = máx(EF[u] : u -> v), EF[v] = ES[v] + t'_v.
   Vuelta: LF[v] = mín(LS[w] : v -> w), LS[v] = LF[v] - t'_v. Holgura
   LS[v] - ES[v]; las etapas con holgura 0 son críticas. Cada etapa y cada
   arista se visitan una vez en cada pasada: Θ(n + m).

2. Decidir qué acelerar con presupuesto B para minimizar la ruta crítica. Es
   NP-difícil (la cadena es el caso particular que ya es la Mochila 0/1):
   - `exacta_serie_paralelo`: si el flujo es serie-paralelo (ramas que no se
     cruzan, como en "paralelo sin cruce"), programación dinámica sobre la
     descomposición: f(b) = menor duración de un subflujo con presupuesto a lo
     sumo b. En serie las duraciones se suman y en paralelo manda la mayor:
         serie:    f(b) = mín_{b1 + b2 = b} f1(b1) + f2(b2)
         paralelo: f(b) = mín_{b1 + b2 = b} máx(f1(b1), f2(b2))
     Cada composición cuesta Θ(B'²) y hay O(n + m) composiciones:
     O((n + m)·B'²), pseudo-polinomial como la mochila.
   - `exacta_fuerza_bruta`: para un DAG cualquiera (con cruces), revisa los
     subconjuntos que caben en el presupuesto y calcula la ruta más larga de
     cada uno: O(2^n·(n + m)).
   - `voraz_ruta_critica`: heurística polinomial del enunciado (4.4) y de la
     guía de la segunda entrega. En cada paso recalcula la ruta crítica (si hay
     varias, la lexicográficamente menor) y acelera, entre las etapas de esa
     ruta que no están aceleradas y caben en el presupuesto restante, la de
     mayor razón d_i/c_i; si empatan, la de mayor d_i y luego la de menor
     índice. Termina cuando ninguna etapa de la ruta cabe. Hay a lo sumo n
     pasos y cada uno cuesta Θ(n + m) (ruta crítica) + O(n) (elección):
     O(n·(n + m)). No da garantía: la razón d_i/c_i no ve que otra etapa
     reduce más con el mismo presupuesto, ni que otra rama queda empatada.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field

from .aceleracion import PresupuestoDemasiadoGrande
from .modelos import InstanciaAceleracion

# Límite de operaciones de las convoluciones de la descomposición serie-paralelo.
LIMITE_OPERACIONES_SP = 50_000_000
MAX_N_EXACTA_DAG = 18

METODO_SERIE_PARALELO = "programación dinámica sobre la descomposición serie-paralelo"
METODO_FUERZA_BRUTA_DAG = "fuerza bruta sobre subconjuntos de etapas"

_EPS = 1e-9


class FlujoConCiclo(ValueError):
    pass


# ---------------------------------------------------------------- estructura

@dataclass
class Estructura:
    """Orden topológico, predecesores y sucesores de las n etapas."""

    n: int
    orden: list[int]
    pred: list[list[int]]
    suc: list[list[int]]


def orden_topologico(n: int, aristas: list[tuple[int, int]]) -> list[int]:
    """Algoritmo de Kahn, Θ(n + m). Lanza FlujoConCiclo si hay un ciclo.

    Entre las etapas disponibles toma primero la de menor índice que entró a
    la cola, así el orden es determinista.
    """
    grado = [0] * n
    suc: list[list[int]] = [[] for _ in range(n)]
    for u, v in aristas:
        suc[u].append(v)
        grado[v] += 1
    cola = deque(v for v in range(n) if grado[v] == 0)
    orden = []
    while cola:
        u = cola.popleft()
        orden.append(u)
        for v in suc[u]:
            grado[v] -= 1
            if grado[v] == 0:
                cola.append(v)
    if len(orden) != n:
        en_ciclo = sorted(v for v in range(n) if grado[v] > 0)
        raise FlujoConCiclo(f"el flujo tiene un ciclo (etapas involucradas: {en_ciclo})")
    return orden


def estructura(inst: InstanciaAceleracion) -> Estructura:
    aristas = inst.aristas_efectivas()
    pred: list[list[int]] = [[] for _ in range(inst.n)]
    suc: list[list[int]] = [[] for _ in range(inst.n)]
    for u, v in aristas:
        pred[v].append(u)
        suc[u].append(v)
    return Estructura(inst.n, orden_topologico(inst.n, aristas), pred, suc)


def duraciones(inst: InstanciaAceleracion, aceleradas) -> list[float]:
    return [e.t - e.d if i in aceleradas else e.t for i, e in enumerate(inst.etapas)]


def _makespan(est: Estructura, dur: list[float]) -> float:
    """Solo la pasada de ida: longitud de la ruta más larga. Θ(n + m)."""
    fin = [0] * est.n
    total = 0
    for v in est.orden:
        inicio = 0
        for u in est.pred[v]:
            if fin[u] > inicio:
                inicio = fin[u]
        fin[v] = inicio + dur[v]
        if fin[v] > total:
            total = fin[v]
    return total


# ---------------------------------------------------------------- ruta más larga

@dataclass
class ResultadoRuta:
    duracion: float
    ruta_critica: list[int]                # índices desde 0, de la primera a la última etapa
    inicio_temprano: list[float]
    fin_temprano: list[float]
    inicio_tardio: list[float]
    holgura: list[float]

    @property
    def criticas(self) -> list[int]:
        return [v for v, h in enumerate(self.holgura) if abs(h) <= _EPS * max(1.0, abs(self.duracion))]


def ruta_mas_larga(inst: InstanciaAceleracion, aceleradas=frozenset(),
                   est: Estructura | None = None) -> ResultadoRuta:
    """Método de la ruta crítica: pasada de ida y de vuelta en orden topológico. Θ(n + m)."""
    est = est or estructura(inst)
    dur = duraciones(inst, aceleradas)
    n = inst.n
    ES, EF = [0] * n, [0] * n
    mejor_pred = [-1] * n
    for v in est.orden:                     # ida
        for u in est.pred[v]:
            if EF[u] > ES[v] or mejor_pred[v] < 0 and EF[u] >= ES[v]:
                ES[v], mejor_pred[v] = EF[u], u
        EF[v] = ES[v] + dur[v]
    total = max(EF, default=0)
    LF = [total] * n
    LS = [0] * n
    for v in reversed(est.orden):           # vuelta
        for w in est.suc[v]:
            if LS[w] < LF[v]:
                LF[v] = LS[w]
        LS[v] = LF[v] - dur[v]
    ruta = []
    if n:
        v = max(range(n), key=lambda k: (EF[k], -k))   # la de menor índice entre las que terminan último
        while v >= 0:
            ruta.append(v)
            v = mejor_pred[v]
        ruta.reverse()
    return ResultadoRuta(total, ruta, ES, EF, LS, [LS[v] - ES[v] for v in range(n)])


MAX_RUTAS_LISTADAS = 20


def rutas_criticas(inst: InstanciaAceleracion, aceleradas=frozenset(), est: Estructura | None = None,
                   maximo: int = MAX_RUTAS_LISTADAS) -> tuple[list[list[int]], int]:
    """Todas las rutas críticas (empates incluidos): (hasta `maximo` rutas, total de rutas).

    Una arista u -> v es "ajustada" si EF[u] = ES[v]: la etapa v empieza justo
    cuando termina u. Las rutas críticas son los caminos de aristas ajustadas
    que terminan en una etapa con EF = duración y empiezan en una etapa sin
    predecesor ajustado. El total se cuenta con una DP en orden topológico,
    Θ(n + m); listar las rutas cuesta O(n) por ruta, por eso se listan a lo
    sumo `maximo` (en un DAG puede haber una cantidad exponencial de empates).
    """
    est = est or estructura(inst)
    res = ruta_mas_larga(inst, aceleradas, est)
    tol = _EPS * max(1.0, abs(res.duracion))
    ES, EF = res.inicio_temprano, res.fin_temprano
    ajustados = [[u for u in est.pred[v] if abs(EF[u] - ES[v]) <= tol] for v in range(inst.n)]
    cuantas = [0] * inst.n                  # rutas ajustadas que terminan en v
    for v in est.orden:
        cuantas[v] = sum(cuantas[u] for u in ajustados[v]) if ajustados[v] else 1
    finales = [v for v in range(inst.n) if abs(EF[v] - res.duracion) <= tol]
    total = sum(cuantas[v] for v in finales)
    rutas: list[list[int]] = []
    pendientes = [(v, [v]) for v in sorted(finales, reverse=True)]
    while pendientes and len(rutas) < maximo:
        v, invertida = pendientes.pop()
        if not ajustados[v]:
            rutas.append(invertida[::-1])
            continue
        pendientes.extend((u, invertida + [u]) for u in sorted(ajustados[v], reverse=True))
    rutas.sort()
    return rutas, total


# ---------------------------------------------------------------- resultados

@dataclass
class SolucionDAG:
    aceleradas: list[int]                  # índices desde 0, en orden creciente
    costo: int
    duracion: float
    metodo: str
    traza: dict = field(default_factory=dict)


def _ids(inst: InstanciaAceleracion, indices) -> list[str]:
    return [inst.etapas[i].nombre or str(i + 1) for i in indices]


def podar(inst: InstanciaAceleracion, aceleradas: list[int], est: Estructura | None = None) -> list[int]:
    """Quita las aceleraciones que no acortan la ruta crítica (de la más cara a la más barata).

    El óptimo de la programación dinámica puede gastar presupuesto sobrante en
    ramas que no son críticas; quitarlas no cambia la duración y baja el costo.
    O(k·(n + m)) con k etapas aceleradas.
    """
    est = est or estructura(inst)
    A = set(aceleradas)
    objetivo = _makespan(est, duraciones(inst, A))
    for i in sorted(A, key=lambda i: (-inst.etapas[i].c, -i)):
        A.discard(i)
        if _makespan(est, duraciones(inst, A)) > objetivo + _EPS * max(1.0, abs(objetivo)):
            A.add(i)
    return sorted(A)


# ---------------------------------------------------------------- serie-paralelo

def _serie(fa: list[float], fb: list[float]) -> tuple[list[float], list[int]]:
    """h(b) = mín_{b1} fa(b1) + fb(b - b1). Θ(B'²)."""
    h, corte = [], []
    for b in range(len(fa)):
        mejor, b_mejor = fa[0] + fb[b], 0
        for b1 in range(1, b + 1):
            v = fa[b1] + fb[b - b1]
            if v < mejor:
                mejor, b_mejor = v, b1
        h.append(mejor)
        corte.append(b_mejor)
    return h, corte


def _paralelo(fa: list[float], fb: list[float]) -> tuple[list[float], list[int]]:
    """h(b) = mín_{b1} máx(fa(b1), fb(b - b1)). Θ(B'²)."""
    h, corte = [], []
    for b in range(len(fa)):
        x, y = fa[0], fb[b]
        mejor, b_mejor = (x if x > y else y), 0
        for b1 in range(1, b + 1):
            x, y = fa[b1], fb[b - b1]
            v = x if x > y else y
            if v < mejor:
                mejor, b_mejor = v, b1
        h.append(mejor)
        corte.append(b_mejor)
    return h, corte


def exacta_serie_paralelo(inst: InstanciaAceleracion, registrar_traza: bool = False) -> SolucionDAG | None:
    """Óptimo exacto si el flujo es serie-paralelo; None si no lo es.

    Se arma una red en la que cada etapa v es una arcada v_ent -> v_sal con
    f_v(b) = t_v - d_v si b >= c_v (y d_v > 0), o t_v si no; cada arista del
    flujo u -> v es una arcada u_sal -> v_ent de duración 0, y una fuente y un
    sumidero virtuales se unen con arcadas de duración 0 a las etapas sin
    predecesor y sin sucesor. Luego se aplican reducciones hasta agotarlas:
      - paralela: dos arcadas con los mismos extremos se funden (mín-máx);
      - en serie: un nodo interno con una sola arcada de entrada y una de
        salida desaparece y sus dos arcadas se funden (mín-suma).
    El flujo es serie-paralelo si queda una sola arcada fuente -> sumidero; su
    función, evaluada en B', es la menor duración posible. Las arcadas de
    duración 0 se funden sin convolución (sumar 0 o tomar el máximo con 0 no
    cambia una función no creciente y no negativa). Cada reducción quita una
    arcada: a lo sumo n + m + (fuentes) + (sumideros) reducciones de Θ(B'²).
    """
    n = inst.n
    c = [e.c for e in inst.etapas]
    Bef = min(inst.presupuesto, sum(c))
    est = estructura(inst)
    m = inst.m
    if (n + m + 2) * (Bef + 1) ** 2 > LIMITE_OPERACIONES_SP:
        raise PresupuestoDemasiadoGrande(
            f"la descomposición serie-paralelo haría unas {(n + m + 2) * (Bef + 1) ** 2:,} operaciones "
            f"(límite {LIMITE_OPERACIONES_SP:,}); es pseudo-polinomial en B")

    # Nodos de la red: 0 = fuente, 1 = sumidero, 2 + 2v = v_ent, 3 + 2v = v_sal
    FUENTE, SUMIDERO = 0, 1
    # Cada arcada guarda (cola, cabeza, función o None si es de duración 0, nodo del árbol)
    # Nodos del árbol: ("etapa", v), ("serie" | "paralelo", hijo_a, hijo_b, corte)
    cola: dict[int, int] = {}
    cabeza: dict[int, int] = {}
    funcion: dict[int, list[float] | None] = {}
    arbol: dict[int, tuple | None] = {}
    salen: dict[int, set[int]] = {x: set() for x in range(2 + 2 * n)}
    entran: dict[int, set[int]] = {x: set() for x in range(2 + 2 * n)}
    siguiente = [0]

    def nueva(u: int, v: int, f: list[float] | None, nodo: tuple | None) -> int:
        e = siguiente[0]
        siguiente[0] += 1
        cola[e], cabeza[e], funcion[e], arbol[e] = u, v, f, nodo
        salen[u].add(e)
        entran[v].add(e)
        return e

    def quitar(e: int) -> None:
        salen[cola[e]].discard(e)
        entran[cabeza[e]].discard(e)
        del cola[e], cabeza[e], funcion[e], arbol[e]

    for v, et in enumerate(inst.etapas):
        f = [et.t - et.d if (b >= et.c and et.d > 0) else et.t for b in range(Bef + 1)]
        nueva(2 + 2 * v, 3 + 2 * v, f, ("etapa", v))
    for u, v in inst.aristas_efectivas():
        nueva(3 + 2 * u, 2 + 2 * v, None, None)
    for v in range(n):
        if not est.pred[v]:
            nueva(FUENTE, 2 + 2 * v, None, None)
        if not est.suc[v]:
            nueva(3 + 2 * v, SUMIDERO, None, None)

    reducciones = {"serie": 0, "paralelo": 0, "convoluciones": 0}

    def fundir(tipo: str, a: int, b: int, u: int, v: int) -> int:
        fa, fb = funcion[a], funcion[b]
        na, nb = arbol[a], arbol[b]
        reducciones[tipo] += 1
        if fa is None:
            f, nodo = fb, nb
        elif fb is None:
            f, nodo = fa, na
        else:
            f, corte = (_serie if tipo == "serie" else _paralelo)(fa, fb)
            nodo = (tipo, na, nb, corte)
            reducciones["convoluciones"] += 1
        quitar(a)
        quitar(b)
        return nueva(u, v, f, nodo)

    pila = list(range(2 + 2 * n))
    while pila:
        x = pila.pop()
        # reducciones paralelas entre las arcadas que salen de x
        por_cabeza: dict[int, int] = {}
        for e in sorted(salen[x]):
            if e not in cola:
                continue
            h = cabeza[e]
            if h in por_cabeza:
                por_cabeza[h] = fundir("paralelo", por_cabeza[h], e, x, h)
                pila.append(h)
            else:
                por_cabeza[h] = e
        # reducción en serie en x
        if x not in (FUENTE, SUMIDERO) and len(entran[x]) == 1 and len(salen[x]) == 1:
            (a,), (b,) = entran[x], salen[x]
            u, v = cola[a], cabeza[b]
            fundir("serie", a, b, u, v)
            pila.extend((u, v))

    if len(cola) != 1:
        return None
    (raiz,) = cola
    if (cola[raiz], cabeza[raiz]) != (FUENTE, SUMIDERO):
        return None

    # Reconstrucción iterativa (el árbol puede tener profundidad n)
    aceleradas = []
    pendientes = [(arbol[raiz], Bef)]
    while pendientes:
        nodo, b = pendientes.pop()
        if nodo is None:
            continue
        if nodo[0] == "etapa":
            et = inst.etapas[nodo[1]]
            if b >= et.c and et.d > 0:
                aceleradas.append(nodo[1])
        else:
            _, na, nb, corte = nodo
            b1 = corte[b]
            pendientes.append((na, b1))
            pendientes.append((nb, b - b1))
    optimo = funcion[raiz][Bef] if funcion[raiz] is not None else 0
    sin_podar = sorted(aceleradas)
    aceleradas = podar(inst, sin_podar, est)
    sol = SolucionDAG(aceleradas=aceleradas, costo=sum(c[i] for i in aceleradas),
                      duracion=optimo, metodo=METODO_SERIE_PARALELO)
    if registrar_traza:
        f_raiz = funcion[raiz] if funcion[raiz] is not None else [0] * (Bef + 1)
        sol.traza = {
            "presupuesto_efectivo": Bef,
            "reducciones_en_serie": reducciones["serie"],
            "reducciones_en_paralelo": reducciones["paralelo"],
            "convoluciones_calculadas": reducciones["convoluciones"],
            "f_flujo_completo": f_raiz if Bef + 1 <= 500 else "omitida por tamaño",
            "aceleradas_antes_de_podar": _ids(inst, sin_podar),
        }
    return sol


# ---------------------------------------------------------------- fuerza bruta

def exacta_fuerza_bruta(inst: InstanciaAceleracion, max_n: int = MAX_N_EXACTA_DAG,
                        registrar_traza: bool = False) -> SolucionDAG | None:
    """Óptimo exacto para cualquier DAG revisando los subconjuntos que caben en B.

    Recorrido en profundidad (primero "no acelerar") que poda las ramas cuyo
    costo ya supera B; en cada hoja calcula la ruta más larga en Θ(n + m). En
    el peor caso (todo cabe) son 2^n hojas: O(2^n·(n + m)). Entre las
    soluciones de igual duración se queda con la de menor costo. Devuelve None
    si n > max_n.
    """
    n = inst.n
    if n > max_n:
        return None
    est = estructura(inst)
    c = [e.c for e in inst.etapas]
    t = [e.t for e in inst.etapas]
    td = [e.t - e.d for e in inst.etapas]
    B = inst.presupuesto
    dur = list(t)
    mejor = [_makespan(est, dur), 0, []]   # duración, costo, aceleradas
    hojas = [0]
    elegidas: list[int] = []

    def visitar(i: int, costo: int) -> None:
        if i == n:
            hojas[0] += 1
            L = _makespan(est, dur)
            if L < mejor[0] - _EPS or (abs(L - mejor[0]) <= _EPS and costo < mejor[1]):
                mejor[0], mejor[1], mejor[2] = L, costo, list(elegidas)
            return
        visitar(i + 1, costo)
        if costo + c[i] <= B and inst.etapas[i].d > 0:
            dur[i] = td[i]
            elegidas.append(i)
            visitar(i + 1, costo + c[i])
            elegidas.pop()
            dur[i] = t[i]

    visitar(0, 0)
    sol = SolucionDAG(aceleradas=sorted(mejor[2]), costo=mejor[1], duracion=mejor[0],
                      metodo=METODO_FUERZA_BRUTA_DAG)
    if registrar_traza:
        sol.traza = {"subconjuntos_evaluados": hojas[0], "subconjuntos_posibles": 2 ** n}
    return sol


def exacta(inst: InstanciaAceleracion, max_n: int = MAX_N_EXACTA_DAG,
           registrar_traza: bool = False) -> tuple[SolucionDAG | None, str]:
    """Elige el método exacto: serie-paralelo si aplica, si no fuerza bruta si n <= max_n."""
    sol = exacta_serie_paralelo(inst, registrar_traza)
    if sol is not None:
        return sol, METODO_SERIE_PARALELO
    motivo = "el flujo no es serie-paralelo (hay aristas que cruzan entre ramas)"
    if 0 <= max_n and inst.n <= max_n:
        sol = exacta_fuerza_bruta(inst, max_n, registrar_traza)
        if sol is not None and registrar_traza:
            sol.traza["motivo"] = motivo
        return sol, METODO_FUERZA_BRUTA_DAG
    limite = "desactivada" if max_n < 0 else f"n = {inst.n} > {max_n}"
    return None, f"omitida ({motivo}; fuerza bruta: {limite})"


# ---------------------------------------------------------------- voraz

def _clave_natural(nombre: str) -> tuple:
    """'E2' < 'E10': compara los tramos numéricos como números."""
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p)
                 for p in re.split(r"(\d+)", nombre) if p)


def rangos(inst: InstanciaAceleracion) -> list[int]:
    """Posición de cada etapa en el orden de sus nombres (o de su índice si no tienen nombre).

    En el formato de la docente un DAG se guarda en orden topológico, así que
    el índice interno no es el del archivo. Los desempates de la heurística
    ("menor índice", "ruta lexicográficamente menor") usan este rango, que
    sigue el orden de los nombres: A < B < C, E01 < E02 < E10.
    """
    if all(e.nombre for e in inst.etapas) and len({e.nombre for e in inst.etapas}) == inst.n:
        orden = sorted(range(inst.n), key=lambda i: _clave_natural(inst.etapas[i].nombre))
    else:
        orden = list(range(inst.n))
    rango = [0] * inst.n
    for k, i in enumerate(orden):
        rango[i] = k
    return rango


def ruta_critica_lexicografica(inst: InstanciaAceleracion, aceleradas=frozenset(),
                               est: Estructura | None = None, res: ResultadoRuta | None = None,
                               rango: list[int] | None = None) -> list[int]:
    """La ruta crítica lexicográficamente menor (comparando etapas por `rangos`). Θ(n + m).

    Una ruta crítica empieza en una etapa crítica con ES = 0, sigue por
    aristas ajustadas (EF[u] = ES[v]) entre etapas críticas y termina en una
    etapa con EF = duración. Desde una etapa crítica que no termina siempre
    hay un sucesor crítico ajustado, así que elegir en cada paso el de menor
    rango da la ruta lexicográficamente menor; un prefijo es menor que sus
    extensiones, por eso se para en la primera etapa con EF = duración.
    """
    est = est or estructura(inst)
    res = res or ruta_mas_larga(inst, aceleradas, est)
    rango = rango or rangos(inst)
    if inst.n == 0:
        return []
    tol = _EPS * max(1.0, abs(res.duracion))
    ES, EF = res.inicio_temprano, res.fin_temprano
    critica = [abs(h) <= tol for h in res.holgura]
    v = min((u for u in range(inst.n) if critica[u] and ES[u] <= tol), key=lambda u: rango[u])
    ruta = [v]
    while abs(EF[v] - res.duracion) > tol:
        v = min((w for w in est.suc[v] if critica[w] and abs(EF[v] - ES[w]) <= tol),
                key=lambda w: rango[w])
        ruta.append(v)
    return ruta


def _mejor_para_acelerar(a, b, rango_a: int, rango_b: int) -> bool:
    """¿La etapa a gana a la b? Mayor d/c, luego mayor d, luego menor rango.

    Las razones se comparan con productos cruzados (d_a·c_b frente a d_b·c_a),
    sin dividir: c puede ser 0 (razón infinita) y no hay redondeo.
    """
    izq, der = a.d * b.c, b.d * a.c
    if izq != der:
        return izq > der
    if a.d != b.d:
        return a.d > b.d
    return rango_a < rango_b


def voraz_ruta_critica(inst: InstanciaAceleracion, registrar_traza: bool = False, regla: int = 0,
                       _permitidas: set[int] | None = None) -> SolucionDAG:
    """Heurística original O(n·(n + m)) y reglas locales de sustentación.

    Cada paso original recalcula la ruta crítica y elige una etapa distinta.
    Las etapas con d = 0 no se consideran. `regla=0` conserva el voraz original;
    1, 2 y 3 aplican intercambio, beam de ancho dos y división en dos grupos.
    """
    if regla not in (0, 1, 2, 3):
        raise ValueError(f"regla debe ser 0, 1, 2 o 3; se recibió {regla}")

    est = estructura(inst)
    rango = rangos(inst)

    if regla == 3 and _permitidas is None:
        orden = sorted(range(inst.n), key=rango.__getitem__)
        mitad = (len(orden) + 1) // 2
        grupos = (set(orden[:mitad]), set(orden[mitad:]))
        soluciones = [
            voraz_ruta_critica(inst, registrar_traza=registrar_traza, _permitidas=grupo)
            for grupo in grupos
        ]
        mejor_i = min(
            range(len(soluciones)),
            key=lambda i: (soluciones[i].duracion, soluciones[i].costo,
                           tuple(rango[v] for v in soluciones[i].aceleradas)),
        )
        mejor = soluciones[mejor_i]
        mejor.metodo = "voraz sobre la ruta crítica (regla 3: dos grupos)"
        if registrar_traza:
            mejor.traza = {
                "regla": "dos grupos equilibrados por rango; cada búsqueda conserva el DAG completo",
                "elecciones": mejor.traza.get("elecciones", []),
                "grupos": [
                    {"etapas_candidatas": _ids(inst, sorted(grupo, key=rango.__getitem__)),
                     "etapas_aceleradas": _ids(inst, solucion.aceleradas),
                     "costo": solucion.costo, "duracion": solucion.duracion,
                     "elecciones": solucion.traza.get("elecciones", [])}
                    for grupo, solucion in zip(grupos, soluciones)
                ],
                "grupo_elegido": mejor_i + 1,
                "ruta_critica_final": _ids(
                    inst, ruta_critica_lexicografica(inst, set(mejor.aceleradas), est,
                                                    ruta_mas_larga(inst, set(mejor.aceleradas), est), rango)),
                "motivo_de_parada": mejor.traza.get("motivo_de_parada", "la búsqueda del grupo terminó"),
            }
        return mejor

    if regla == 2:
        planes = [{"A": set(), "restante": inst.presupuesto, "pasos": [],
                   "duracion": ruta_mas_larga(inst, frozenset(), est).duracion, "terminado": False}]
        while any(not plan["terminado"] for plan in planes):
            siguientes = []
            for plan in planes:
                if plan["terminado"]:
                    siguientes.append(plan)
                    continue
                A_plan = plan["A"]
                resultado_ruta = ruta_mas_larga(inst, A_plan, est)
                ruta = ruta_critica_lexicografica(inst, A_plan, est, resultado_ruta, rango)
                mejores = [-1, -1]
                for v in ruta:
                    et = inst.etapas[v]
                    if v in A_plan or et.c > plan["restante"] or et.d <= 0:
                        continue
                    if mejores[0] < 0 or _mejor_para_acelerar(
                            et, inst.etapas[mejores[0]], rango[v], rango[mejores[0]]):
                        mejores[1] = mejores[0]
                        mejores[0] = v
                    elif mejores[1] < 0 or _mejor_para_acelerar(
                            et, inst.etapas[mejores[1]], rango[v], rango[mejores[1]]):
                        mejores[1] = v
                elegibles = [v for v in mejores if v >= 0]
                if not elegibles:
                    plan["terminado"] = True
                    siguientes.append(plan)
                    continue
                for v in elegibles:
                    et = inst.etapas[v]
                    nuevo_A = A_plan | {v}
                    nuevo_restante = plan["restante"] - et.c
                    nueva_duracion = ruta_mas_larga(inst, nuevo_A, est).duracion
                    paso = {"paso": len(plan["pasos"]) + 1,
                            "ruta_critica": _ids(inst, ruta),
                            "duracion_antes": resultado_ruta.duracion,
                            "candidatos": _ids(inst, elegibles),
                            "etapa": _ids(inst, [v])[0],
                            "costo": et.c, "reduccion_d": et.d,
                            "razon_d_sobre_c": "infinita" if et.c == 0 else round(et.d / et.c, 6),
                            "presupuesto_restante": nuevo_restante,
                            "duracion_despues": nueva_duracion}
                    siguientes.append({
                        "A": nuevo_A,
                        "restante": nuevo_restante,
                        "pasos": plan["pasos"] + [paso],
                        "duracion": nueva_duracion,
                        "terminado": False,
                    })

            # Mantener dos planes por duración actual, costo y orden estable evita
            # explorar todas las combinaciones.
            siguientes.sort(key=lambda plan: (
                plan["duracion"], inst.presupuesto - plan["restante"],
                tuple(sorted(rango[v] for v in plan["A"])),
            ))
            planes = siguientes[:2]

        mejor = min(
            planes,
            key=lambda plan: (plan["duracion"], inst.presupuesto - plan["restante"],
                              tuple(sorted(rango[v] for v in plan["A"]))),
        )
        sol = SolucionDAG(
            aceleradas=sorted(mejor["A"]),
            costo=inst.presupuesto - mejor["restante"],
            duracion=mejor["duracion"],
            metodo="voraz sobre la ruta crítica (regla 2: dos candidatos)",
        )
        if registrar_traza:
            sol.traza = {
                "regla": "beam de ancho 2; cada plan expande sus dos mejores candidatas",
                "elecciones": mejor["pasos"],
                "ruta_critica_final": _ids(
                    inst, ruta_critica_lexicografica(inst, set(sol.aceleradas), est,
                                                    ruta_mas_larga(inst, set(sol.aceleradas), est), rango)),
                "planes_finales": [
                    {"etapas_aceleradas": _ids(inst, sorted(plan["A"])),
                     "costo": inst.presupuesto - plan["restante"],
                     "presupuesto_restante": plan["restante"],
                     "duracion": plan["duracion"], "elecciones": plan["pasos"]}
                    for plan in planes
                ],
                "plan_elegido": _ids(inst, sol.aceleradas),
                "motivo_de_parada": "los planes conservados no tienen más candidatas factibles",
            }
        return sol

    A: set[int] = set()
    restante = inst.presupuesto
    pasos = []
    while True:
        res = ruta_mas_larga(inst, A, est)
        ruta = ruta_critica_lexicografica(inst, A, est, res, rango)
        mejor = -1
        for v in ruta:
            et = inst.etapas[v]
            if v in A or et.c > restante or et.d <= 0 or (
                    _permitidas is not None and v not in _permitidas):
                continue
            if mejor < 0 or _mejor_para_acelerar(et, inst.etapas[mejor], rango[v], rango[mejor]):
                mejor = v
        if mejor < 0:
            break
        A.add(mejor)
        et = inst.etapas[mejor]
        restante -= et.c
        if registrar_traza:
            pasos.append({"paso": len(pasos) + 1,
                          "ruta_critica": _ids(inst, ruta),
                          "duracion_antes": res.duracion,
                          "etapa": _ids(inst, [mejor])[0],
                          "costo": et.c, "reduccion_d": et.d,
                          "razon_d_sobre_c": "infinita" if et.c == 0 else round(et.d / et.c, 6),
                          "duracion_despues": _makespan(est, duraciones(inst, A)),
                          "presupuesto_restante": restante})

    intercambios = []
    if regla == 1:
        while True:
            duracion_actual = ruta_mas_larga(inst, A, est).duracion
            mejor_intercambio = None
            mejor_clave = None
            for quitar in sorted(A, key=rango.__getitem__):
                sin_quitar = A - {quitar}
                costo_sin_quitar = sum(inst.etapas[i].c for i in sin_quitar)
                ruta_sin_quitar_res = ruta_mas_larga(inst, sin_quitar, est)
                ruta_sin_quitar = ruta_critica_lexicografica(
                    inst, sin_quitar, est, ruta_sin_quitar_res, rango)
                for agregar in sorted(ruta_sin_quitar, key=rango.__getitem__):
                    et = inst.etapas[agregar]
                    if (agregar == quitar or agregar in sin_quitar or et.d <= 0
                            or et.c > inst.presupuesto - costo_sin_quitar):
                        continue
                    propuesta = sin_quitar | {agregar}
                    duracion = ruta_mas_larga(inst, propuesta, est).duracion
                    tolerancia = _EPS * max(1.0, abs(duracion_actual))
                    if duracion >= duracion_actual - tolerancia:
                        continue
                    clave = (duracion, costo_sin_quitar + et.c, rango[quitar], rango[agregar])
                    if mejor_clave is None or clave < mejor_clave:
                        mejor_clave = clave
                        mejor_intercambio = (propuesta, quitar, agregar, duracion)
            if mejor_intercambio is None:
                break
            A, quitar, agregar, duracion = mejor_intercambio
            restante = inst.presupuesto - sum(inst.etapas[i].c for i in A)
            intercambios.append({
                "quitar": _ids(inst, [quitar])[0],
                "agregar": _ids(inst, [agregar])[0],
                "duracion_despues": duracion,
                "presupuesto_restante": restante,
            })

    final = ruta_mas_larga(inst, A, est)
    metodo = ("voraz sobre la ruta crítica (regla 1: intercambio)" if regla == 1
              else "voraz sobre la ruta crítica (mayor d/c)")
    sol = SolucionDAG(aceleradas=sorted(A), costo=inst.presupuesto - restante, duracion=final.duracion,
                      metodo=metodo)
    if registrar_traza:
        sol.traza = {"regla": "en la ruta crítica lexicográficamente menor, la etapa no acelerada que cabe "
                              "con mayor d/c; empates: mayor d y luego menor índice",
                     "elecciones": pasos,
                     "ruta_critica_final": _ids(inst, ruta_critica_lexicografica(inst, A, est, final, rango)),
                     "motivo_de_parada": "ninguna etapa no acelerada de la ruta crítica cabe en el "
                                         f"presupuesto restante ({restante})"}
        if regla == 1:
            sol.traza["intercambios_aceptados"] = intercambios
            sol.traza["regla"] = "voraz original seguido de intercambios que reducen estrictamente la duración"
        if _permitidas is not None:
            sol.traza["etapas_permitidas"] = _ids(inst, sorted(_permitidas, key=rango.__getitem__))
    return sol


# ---------------------------------------------------------------- todo junto

@dataclass
class ResultadoDAG:
    duracion_sin_acelerar: float
    ruta_critica_sin_acelerar: list[str]
    exacto: SolucionDAG | None
    metodo_exacto: str
    voraz: SolucionDAG
    traza: dict = field(default_factory=dict)


def resolver_dag(inst: InstanciaAceleracion, max_n_exacta: int = MAX_N_EXACTA_DAG,
                 registrar_traza: bool = False, regla_voraz: int = 0) -> ResultadoDAG:
    """Primero la ruta más larga sin acelerar, después qué acelerar (exacto y voraz)."""
    est = estructura(inst)
    rango = rangos(inst)
    base = ruta_mas_larga(inst, frozenset(), est)
    ruta_base = ruta_critica_lexicografica(inst, frozenset(), est, base, rango)
    opt, metodo = exacta(inst, max_n_exacta, registrar_traza)
    voraz = voraz_ruta_critica(inst, registrar_traza, regla=regla_voraz)
    res = ResultadoDAG(base.duracion, _ids(inst, ruta_base), opt, metodo, voraz)
    if registrar_traza:
        nombres = _ids(inst, range(inst.n))
        traza = {
            "orden_topologico": _ids(inst, est.orden),
            "ruta_mas_larga_sin_acelerar": {
                "duracion": base.duracion,
                "ruta_critica": _ids(inst, ruta_base),
                **_rutas_traza(inst, frozenset(), est),
                "etapas": [{"id": nombres[v], "ES": base.inicio_temprano[v], "EF": base.fin_temprano[v],
                            "LS": base.inicio_tardio[v], "holgura": base.holgura[v]}
                           for v in est.orden],
            },
        }
        for nombre, sol in (("exacto", opt), ("voraz", voraz)):
            if sol is None:
                continue
            despues = ruta_mas_larga(inst, set(sol.aceleradas), est)
            traza[nombre] = sol.traza | {
                "ruta_critica_despues": _ids(inst, ruta_critica_lexicografica(
                    inst, set(sol.aceleradas), est, despues, rango)),
                **{k + "_despues": v for k, v in _rutas_traza(inst, set(sol.aceleradas), est).items()},
                "verificacion": {
                    "costo_dentro_del_presupuesto": sol.costo <= inst.presupuesto,
                    "duracion_coincide_con_ruta_mas_larga":
                        abs(despues.duracion - sol.duracion) <= _EPS * max(1.0, abs(sol.duracion)),
                },
            }
        res.traza = traza
    return res


def _rutas_traza(inst: InstanciaAceleracion, aceleradas, est: Estructura) -> dict:
    rutas, total = rutas_criticas(inst, aceleradas, est)
    return {"rutas_criticas": [_ids(inst, r) for r in rutas], "numero_de_rutas_criticas": total}


def solucion_como_dict(inst: InstanciaAceleracion, sol: SolucionDAG) -> dict:
    return {
        "metodo": sol.metodo,
        "etapas_aceleradas_id": _ids(inst, sorted(sol.aceleradas, key=rangos(inst).__getitem__)),
        "costo_total": sol.costo,
        "presupuesto": inst.presupuesto,
        "duracion_minima": sol.duracion,
    }
