"""Validación experimental: tiempo y memoria medidos contra T(n) y M(n).

Uso:
    python -m ruta.experimentos --salida resultados_experimentos
    python -m ruta.experimentos --rapido --salida /tmp/prueba      # tamaños pequeños

Para cada algoritmo se generan instancias sintéticas (con semilla) de al menos
5 tamaños crecientes. Por cada tamaño y semilla se toma la mediana de varias
repeticiones medidas con time.perf_counter (solo el algoritmo, sin generar ni
leer la instancia), y por tamaño se reporta la mediana entre semillas.

Comparación con la teoría: si el tiempo es Θ(T(n)), el cociente tiempo/T(n)
tiende a una constante c. Se ajusta c por mínimos cuadrados (recta por el
origen, c = Σ t·T / Σ T²) y se reportan los cocientes por tamaño: si son
parecidos, el crecimiento observado coincide con el teórico. También se
reporta la pendiente de log(tiempo) contra log(n), que estima el exponente
observado, junto a la de log T(n). Para los algoritmos exactos se usan
instancias de peor caso (sin poda); para los voraces, T(n) es una cota
superior y en instancias aleatorias el número de pasos suele ser menor.

Memoria: el pico de memoria Python de una llamada aparte (tracemalloc), que se
compara con la memoria teórica M(n) de cada algoritmo del mismo modo que el
tiempo. Algunos experimentos barren el presupuesto B con n fijo, para separar
el efecto de n y el de B en los algoritmos pseudo-polinomiales.

Salida en la carpeta indicada:
    tiempos.csv           una fila por experimento y tamaño
    resumen.txt           constante ajustada y cocientes por experimento
    <experimento>.png     tiempo medido y c·T(n) contra n (si hay matplotlib)
    <experimento>_memoria.png  memoria medida y c·M(n) contra n
    perdida_conjunto.csv  variante 2: reducción de tiempo que se pierde al auditar con el voraz
    perdida_conjunto.png  pérdida media medida y pérdida máxima que permite la cota H(d)
    calidad_ponderada.csv/.png  variante 1: costo del voraz contra el óptimo por enumeración y H(d)
    calidad_dag.csv/.png  variantes 3 y 4: duración de la heurística contra el óptimo por enumeración
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable

from . import __version__, aceleracion, auditoria, conjunto, grafo
from .generador import generar_caso
from .io_casos import caso_desde_dict
from .modelos import InstanciaAceleracion, InstanciaAuditoria


@dataclass
class Experimento:
    nombre: str
    descripcion: str
    variable: str                         # nombre del eje x
    tamanos: list[int]
    tamanos_rapido: list[int]
    preparar: Callable[[int, int], tuple[Callable[[], object], dict]]   # (tamaño, semilla) -> (función, parámetros)
    teoria: Callable[[dict], float]
    formula: str
    escala_log: bool = False
    memoria: Callable[[dict], float] | None = None   # M(n): memoria teórica (en unidades)
    formula_memoria: str = ""


def _sumar_c(etapas) -> int:
    return sum(e.c for e in etapas)


# ---------------------------------------------------------------- preparación de instancias

def _mochila(n: int, semilla: int, B: int = 400):
    caso = caso_desde_dict(generar_caso("e", n, B, 0, 0, semilla))
    inst = caso.aceleracion
    Bef = min(inst.presupuesto, _sumar_c(inst.etapas))
    return (lambda: aceleracion.resolver(inst)), {"n": n, "B_efectivo": Bef}


def _mochila_B(B: int, semilla: int):
    return _mochila(400, semilla, B)


def _ruta_mas_larga(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", n, 0, 0, 0, semilla, flujo="general", grado=3))
    inst = caso.aceleracion
    est = grafo.estructura(inst)
    return (lambda: grafo.ruta_mas_larga(inst, frozenset(), est)), {"n": n, "m": inst.m}


def _serie_paralelo(n: int, semilla: int, B: int = 40):
    caso = caso_desde_dict(generar_caso("e", n, B, 0, 0, semilla, flujo="serie_paralelo"))
    inst = caso.aceleracion
    Bef = min(inst.presupuesto, _sumar_c(inst.etapas))
    return (lambda: grafo.exacta_serie_paralelo(inst)), {"n": n, "m": inst.m, "B_efectivo": Bef}


def _serie_paralelo_B(B: int, semilla: int):
    return _serie_paralelo(40, semilla, B)


def _fuerza_bruta_dag(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", n, 10 ** 6, 0, 0, semilla, flujo="general"))
    # Peor caso: el presupuesto alcanza para todo y toda etapa reduce algo (d >= 1), así
    # que no hay poda y se revisan los 2^n subconjuntos.
    etapas = [replace(e, d=max(e.d, 1)) for e in caso.aceleracion.etapas]
    inst = InstanciaAceleracion(etapas, caso.aceleracion.presupuesto, caso.aceleracion.aristas)
    return (lambda: grafo.exacta_fuerza_bruta(inst, max_n=n)), {"n": n, "m": inst.m}


def _voraz_dag(n: int, semilla: int):
    # Peor caso: cadena con aristas de salto (i -> i+1 e i -> i+2, m = 2n - 3). Todas las
    # etapas están en la ruta crítica, el presupuesto alcanza para todas y d >= 1, así que
    # la heurística hace n pasos de Θ(n + m).
    caso = caso_desde_dict(generar_caso("e", n, 0, 0, 0, semilla))
    etapas = [replace(e, d=max(e.d, 1)) for e in caso.aceleracion.etapas]
    aristas = [(i, i + 1) for i in range(n - 1)] + [(i, i + 2) for i in range(n - 2)]
    inst = InstanciaAceleracion(etapas, _sumar_c(etapas), aristas)
    return (lambda: grafo.voraz_ruta_critica(inst)), {"n": n, "m": inst.m}


def _voraz_ponderado(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", 0, 0, n, n, semilla, p=0.05, costos_auditoria=True,
                                        importancias=True))
    inst = caso.auditoria_ponderada or caso.auditoria
    return (lambda: auditoria.voraz_ponderado(inst)), {"n": n, "r": n}


def _exacta_ponderada(r: int, semilla: int):
    # Peor caso: n = 2r candidatas, r de ellas de una sola categoría, así que las 2^r
    # máscaras son alcanzables y desde cada una se prueban las n candidatas.
    rng = random.Random(semilla)
    conjuntos = [frozenset({k}) for k in range(r)]
    conjuntos += [frozenset(k for k in range(r) if rng.random() < 0.3) for _ in range(r)]
    inst = InstanciaAuditoria([str(k) for k in range(r)], conjuntos,
                              costos=[rng.randint(1, 10) for _ in conjuntos],
                              importancias=[rng.randint(1, 5) for _ in range(r)])
    return (lambda: auditoria.exacta_ponderada_por_categorias(inst)), {"n": 2 * r, "r": r}


def _conjunto(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", n, 0, n, 10, semilla, p=0.2, costos_auditoria=True,
                                        presupuesto_conjunto=300))
    aud = caso.auditoria_ponderada or caso.auditoria
    return (lambda: conjunto.exacto(caso.flujo, aud, 300)), {"n": n, "r": 10, "B": 300}


_NM = lambda p: p["n"] + p["m"]   # noqa: E731

TAMANOS_PERDIDA, TAMANOS_PERDIDA_RAPIDO, SEMILLAS_PERDIDA = [10, 20, 40, 80, 160], [5, 10, 15, 20, 25], 30


def analisis_perdida_conjunto(rapido: bool, semillas: int = SEMILLAS_PERDIDA) -> list[dict]:
    """Variante 2: cuánta reducción de tiempo se pierde si la cobertura la hace el voraz.

    Por cada tamaño n (cadena de n etapas, n candidatas de auditoría con costo,
    r = 10 categorías) y semilla: a* = costo de la cobertura mínima, a_v = costo
    del voraz y B = a* + Σc/2. Con la última fila K(b) = DP[n][b] de una sola
    mochila con presupuesto B - a* se leen la pérdida real K(B - a*) - K(B - a_v)
    y la mayor pérdida que permite la cota a_v <= H(d)·a*.
    """
    filas = []
    for n in (TAMANOS_PERDIDA_RAPIDO if rapido else TAMANOS_PERDIDA):
        perdidas, cotas, relativas, excesos = [], [], [], []
        for semilla in range(semillas):
            caso = caso_desde_dict(generar_caso("p", n, 0, n, 10, 1000 * n + semilla, p=0.2,
                                                costos_auditoria=True))
            aud = caso.auditoria_ponderada or caso.auditoria
            if not auditoria.verificar_factibilidad(aud)[0]:
                continue
            a_opt = auditoria.costo_de(aud, auditoria.optimo_exacto_ponderado(aud)[0])
            a_vz = auditoria.voraz_ponderado(aud).costo
            B = a_opt + _sumar_c(caso.flujo.etapas) // 2
            pf = conjunto.perdida_por_ultima_fila(caso.flujo, aud, B, a_opt, a_vz)
            perdidas.append(pf["reduccion_perdida"])
            cota = pf["perdida_maxima_segun_cota"]
            cotas.append(cota if isinstance(cota, (int, float)) else pf["reduccion_exacta"])
            relativas.append(pf["reduccion_perdida"] / pf["reduccion_exacta"] if pf["reduccion_exacta"] else 0.0)
            excesos.append(a_vz / a_opt if a_opt else 1.0)
        filas.append({
            "n": n, "instancias": len(perdidas),
            "exceso_auditoria_medio_av_sobre_aopt": round(statistics.mean(excesos), 4),
            "exceso_auditoria_maximo": round(max(excesos), 4),
            "perdida_media": round(statistics.mean(perdidas), 4),
            "perdida_maxima": max(perdidas),
            "perdida_relativa_media": round(statistics.mean(relativas), 4),
            "fraccion_con_perdida": round(sum(1 for x in perdidas if x > 0) / len(perdidas), 4),
            "perdida_media_permitida_por_la_cota": round(statistics.mean(cotas), 4),
            "cumple_la_cota": all(x <= c for x, c in zip(perdidas, cotas)),
        })
    return filas


def _graficar_perdida(filas: list[dict], destino: Path) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    x = [f["n"] for f in filas]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(x, [f["perdida_media"] for f in filas], "o-", label="pérdida media medida")
    ax.plot(x, [f["perdida_maxima"] for f in filas], "s--", label="pérdida máxima medida")
    ax.plot(x, [f["perdida_media_permitida_por_la_cota"] for f in filas], "^:",
            label="pérdida que permite la cota H(d)·a*")
    ax.set_xlabel("n (etapas = candidatas de auditoría)")
    ax.set_ylabel("reducción de tiempo perdida")
    ax.set_title("Variante 2: costo de auditar con el voraz")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(destino, dpi=120)
    plt.close(fig)
    return True

TAMANOS_CALIDAD, TAMANOS_CALIDAD_RAPIDO, SEMILLAS_CALIDAD = [6, 8, 10, 12, 14], [4, 5, 6, 7, 8], 30


def analisis_calidad_ponderada(rapido: bool, semillas: int = SEMILLAS_CALIDAD) -> list[dict]:
    """Variante 1: costo del voraz ponderado contra el costo óptimo calculado por enumeración.

    Por cada n (candidatas, r = 8 categorías) y semilla: costo del voraz, costo
    óptimo por fuerza bruta sobre los 2^n subconjuntos (`exacta_ponderada`) y la
    cota H(d) de Chvátal (H(d_w) si las importancias no son todas 1). Las
    semillas pares usan importancias distintas de 1.
    """
    filas = []
    for n in (TAMANOS_CALIDAD_RAPIDO if rapido else TAMANOS_CALIDAD):
        razones, cotas, holguras = [], [], []
        for s in range(semillas):
            caso = caso_desde_dict(generar_caso("q", 0, 0, n, 8, 5000 * n + s, p=0.3, costos_auditoria=True,
                                                importancias=s % 2 == 0))
            aud = caso.auditoria_ponderada or caso.auditoria
            opt = auditoria.costo_de(aud, auditoria.exacta_ponderada(aud, max_n=n))
            vz = auditoria.voraz_ponderado(aud).costo
            cota = auditoria.armonico(aud.d_ponderado)
            razones.append(vz / opt)
            cotas.append(cota)
            holguras.append(cota - vz / opt)
        filas.append({
            "n": n, "r": 8, "instancias": len(razones),
            "razon_media_voraz_sobre_optimo": round(statistics.mean(razones), 4),
            "razon_maxima": round(max(razones), 4),
            "fraccion_optima": round(sum(1 for x in razones if x <= 1 + 1e-9) / len(razones), 4),
            "cota_H_media": round(statistics.mean(cotas), 4),
            "cota_H_minima": round(min(cotas), 4),
            "holgura_minima_cota_menos_razon": round(min(holguras), 4),
            "cumple_la_cota": all(h >= -1e-9 for h in holguras),
        })
    return filas


def analisis_calidad_dag(rapido: bool, semillas: int = SEMILLAS_CALIDAD) -> list[dict]:
    """Variantes 3 y 4: duración de la heurística sobre la ruta crítica contra el óptimo.

    Por cada tipo de flujo (serie-paralelo, sin cruces; general, con cruces), n y
    semilla: B = Σc/3, óptimo por enumeración (`exacta_fuerza_bruta`) y
    heurística. Se reporta la razón duración(heurística)/duración(óptimo), que es
    >= 1, y la fracción de la reducción óptima que logra la heurística.
    """
    filas = []
    for flujo in ("serie_paralelo", "general"):
        for n in (TAMANOS_CALIDAD_RAPIDO if rapido else TAMANOS_CALIDAD):
            razones, fracciones = [], []
            for s in range(semillas):
                caso = caso_desde_dict(generar_caso("q", n, 0, 0, 0, 7000 * n + s, flujo=flujo))
                inst = caso.aceleracion.con_presupuesto(_sumar_c(caso.aceleracion.etapas) // 3)
                base = grafo.ruta_mas_larga(inst).duracion
                opt = grafo.exacta_fuerza_bruta(inst, max_n=n).duracion
                heur = grafo.voraz_ruta_critica(inst).duracion
                razones.append(heur / opt)
                fracciones.append((base - heur) / (base - opt) if base > opt else 1.0)
            filas.append({
                "flujo": flujo, "n": n, "instancias": len(razones),
                "razon_media_heuristica_sobre_optimo": round(statistics.mean(razones), 4),
                "razon_maxima": round(max(razones), 4),
                "fraccion_optima": round(sum(1 for x in razones if x <= 1 + 1e-9) / len(razones), 4),
                "fraccion_media_de_la_reduccion_optima": round(statistics.mean(fracciones), 4),
            })
    return filas


def _graficar_calidad(filas: list[dict], destino: Path, titulo: str, clave_razon: str,
                      series: dict[str, list[dict]], cota: str | None = None) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for nombre, fs in series.items():
        x = [f["n"] for f in fs]
        ax.plot(x, [f[clave_razon] for f in fs], "o-", label=f"razón media{nombre}")
        ax.plot(x, [f["razon_maxima"] for f in fs], "s--", label=f"razón máxima{nombre}")
    if cota:
        ax.plot([f["n"] for f in filas], [f[cota] for f in filas], "^:", label="cota H(d) mínima de la muestra")
    ax.axhline(1.0, color="gray", lw=0.8)
    ax.set_xlabel("n")
    ax.set_ylabel("heurística / óptimo")
    ax.set_title(titulo)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(destino, dpi=120)
    plt.close(fig)
    return True


def _escribir_csv(filas: list[dict], destino: Path) -> None:
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)


EXPERIMENTOS = [
    Experimento("mochila_cadena", "Parte 1: programación dinámica (Mochila 0/1) en una cadena",
                "n (etapas)", [100, 200, 400, 800, 1600], [10, 20, 40, 80, 160],
                _mochila, lambda p: p["n"] * (p["B_efectivo"] + 1), "n·(B'+1)",
                memoria=lambda p: (p["n"] + 1) * (p["B_efectivo"] + 1), formula_memoria="(n+1)·(B'+1)"),
    Experimento("mochila_B", "Parte 1: mochila con n = 400 fijo y presupuesto creciente",
                "B (presupuesto)", [100, 200, 400, 800, 1600], [10, 20, 40, 80, 160],
                _mochila_B, lambda p: p["n"] * (p["B_efectivo"] + 1), "n·(B'+1)",
                memoria=lambda p: (p["n"] + 1) * (p["B_efectivo"] + 1), formula_memoria="(n+1)·(B'+1)"),
    Experimento("ruta_mas_larga_dag", "Variante 3: ruta más larga en el DAG (orden topológico)",
                "n (etapas)", [2000, 4000, 8000, 16000, 32000], [100, 200, 400, 800, 1600],
                _ruta_mas_larga, _NM, "n + m", memoria=_NM, formula_memoria="n + m"),
    Experimento("serie_paralelo_dag", "Variante 3: programación dinámica serie-paralelo (sin cruces)",
                "n (etapas)", [20, 40, 80, 160, 320], [5, 10, 20, 40, 80],
                _serie_paralelo, lambda p: (p["n"] + p["m"]) * (p["B_efectivo"] + 1) ** 2, "(n+m)·(B'+1)²",
                memoria=lambda p: (p["n"] + p["m"]) * (p["B_efectivo"] + 1), formula_memoria="(n+m)·(B'+1)"),
    Experimento("serie_paralelo_B", "Variante 3: serie-paralelo con n = 40 fijo y presupuesto creciente",
                "B (presupuesto)", [15, 30, 60, 90, 120], [2, 4, 6, 8, 10],
                _serie_paralelo_B, lambda p: (p["n"] + p["m"]) * (p["B_efectivo"] + 1) ** 2, "(n+m)·(B'+1)²",
                memoria=lambda p: (p["n"] + p["m"]) * (p["B_efectivo"] + 1), formula_memoria="(n+m)·(B'+1)"),
    Experimento("fuerza_bruta_dag", "Variante 3: fuerza bruta en un DAG con cruces",
                "n (etapas)", [8, 10, 12, 14, 16], [4, 5, 6, 7, 8],
                _fuerza_bruta_dag, lambda p: 2 ** p["n"] * (p["n"] + p["m"]), "2^n·(n+m)", escala_log=True,
                memoria=_NM, formula_memoria="n + m"),
    Experimento("voraz_dag", "Variante 3: heurística sobre la ruta crítica (peor caso: n pasos)",
                "n (etapas)", [25, 50, 100, 200, 400], [5, 10, 20, 40, 80],
                _voraz_dag, lambda p: p["n"] * (p["n"] + p["m"]), "n·(n+m)",
                memoria=_NM, formula_memoria="n + m"),
    Experimento("voraz_ponderado", "Variante 1: voraz de cobertura ponderada (n = r)",
                "n = r", [50, 100, 200, 400, 800], [5, 10, 20, 40, 80],
                _voraz_ponderado, lambda p: p["n"] * p["r"] * min(p["n"], p["r"]), "n·r·mín(n, r)",
                memoria=lambda p: p["n"] * p["r"], formula_memoria="n·r (bits de las máscaras)"),
    Experimento("exacta_ponderada_categorias", "Variante 1: cobertura de costo mínimo por subconjuntos de categorías",
                "r (categorías)", [8, 10, 12, 14, 16], [3, 4, 5, 6, 7],
                _exacta_ponderada, lambda p: p["n"] * 2 ** p["r"], "n·2^r", escala_log=True,
                memoria=lambda p: 2 ** p["r"], formula_memoria="2^r"),
    Experimento("presupuesto_conjunto", "Variante 2: cobertura mínima + mochila con lo que sobra (r = 10, B = 300)",
                "n (etapas = interacciones)", [50, 100, 200, 400, 800], [5, 10, 20, 40, 80],
                _conjunto, lambda p: p["n"] * 2 ** p["r"] + p["n"] * p["B"], "n·2^r + n·B",
                memoria=lambda p: 2 ** p["r"] + p["n"] * p["B"], formula_memoria="2^r + n·B"),
]


def _medir(funcion: Callable[[], object], repeticiones: int) -> float:
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append((time.perf_counter() - inicio) * 1000.0)
    return statistics.median(tiempos)


def _medir_memoria(funcion: Callable[[], object]) -> int:
    """Pico de memoria Python (bytes) de una llamada, con tracemalloc.

    Se mide en una llamada aparte, porque tracemalloc hace más lenta la ejecución
    y no debe afectar los tiempos. Es memoria de objetos Python, no la del proceso.
    """
    tracemalloc.start()
    try:
        funcion()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def _ajustar(filas: list[dict], y: str, teoria: str) -> float:
    """c de mínimos cuadrados por el origen: y ≈ c·teoria."""
    num = sum(f[y] * f[teoria] for f in filas)
    den = sum(f[teoria] ** 2 for f in filas)
    return num / den if den else 0.0


def _pendiente(x: list[float], y: list[float]) -> float | str:
    """Pendiente de la recta de mínimos cuadrados de log y contra log x (exponente observado)."""
    puntos = [(math.log(a), math.log(b)) for a, b in zip(x, y) if a > 0 and b > 0]
    if len(puntos) < 2:
        return ""
    mx = sum(p[0] for p in puntos) / len(puntos)
    my = sum(p[1] for p in puntos) / len(puntos)
    den = sum((p[0] - mx) ** 2 for p in puntos)
    return round(sum((p[0] - mx) * (p[1] - my) for p in puntos) / den, 3) if den else ""


def correr(exp: Experimento, rapido: bool, semillas: int, repeticiones: int) -> list[dict]:
    filas = []
    for tam in (exp.tamanos_rapido if rapido else exp.tamanos):
        medidas, teorias, memorias, m_teorias, parametros = [], [], [], [], {}
        for s in range(1, semillas + 1):
            funcion, parametros = exp.preparar(tam, s)
            medidas.append(_medir(funcion, repeticiones))
            teorias.append(exp.teoria(parametros))
            memorias.append(_medir_memoria(funcion))
            if exp.memoria:
                m_teorias.append(exp.memoria(parametros))
        filas.append({"experimento": exp.nombre, "tamano": tam,
                      "parametros": "; ".join(f"{k}={v}" for k, v in parametros.items()),
                      "T_teorica": statistics.median(teorias),
                      "tiempo_mediana_ms": round(statistics.median(medidas), 6),
                      "tiempo_min_ms": round(min(medidas), 6),
                      "memoria_pico_bytes": int(statistics.median(memorias)),
                      "M_teorica": statistics.median(m_teorias) if m_teorias else ""})
    c = _ajustar(filas, "tiempo_mediana_ms", "T_teorica")
    c_mem = _ajustar(filas, "memoria_pico_bytes", "M_teorica") if exp.memoria else ""
    pend_mem = _pendiente([f["tamano"] for f in filas], [f["memoria_pico_bytes"] for f in filas])
    pend_medida = _pendiente([f["tamano"] for f in filas], [f["tiempo_mediana_ms"] for f in filas])
    pend_teorica = _pendiente([f["tamano"] for f in filas], [f["T_teorica"] for f in filas])
    for f in filas:
        f["c_ajustada"] = c
        f["pendiente_log_log_medida"] = pend_medida
        f["pendiente_log_log_teorica"] = pend_teorica
        f["cociente_tiempo_sobre_T"] = f["tiempo_mediana_ms"] / f["T_teorica"] if f["T_teorica"] else ""
        f["c_memoria_bytes_por_unidad"] = c_mem
        f["pendiente_log_log_memoria"] = pend_mem
    return filas


def _graficar(exp: Experimento, filas: list[dict], destino: Path, memoria: bool = False) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    if memoria and not exp.memoria:
        return True
    x = [f["tamano"] for f in filas]
    if memoria:
        y = [f["memoria_pico_bytes"] / 1024 for f in filas]
        teoria = [f["c_memoria_bytes_por_unidad"] * f["M_teorica"] / 1024 for f in filas]
        etiqueta_y, medido, formula = "memoria pico (KiB, tracemalloc)", "memoria medida (mediana)", \
            f"c·M(n), M(n) = {exp.formula_memoria}"
    else:
        y = [f["tiempo_mediana_ms"] for f in filas]
        teoria = [f["c_ajustada"] * f["T_teorica"] for f in filas]
        etiqueta_y, medido, formula = "tiempo (ms)", "tiempo medido (mediana)", f"c·T(n), T(n) = {exp.formula}"
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(x, y, "o", color="#1f5aa6", label=medido)
    ax.plot(x, teoria, "-", color="#d1495b", label=formula)
    if exp.escala_log and not memoria:
        ax.set_yscale("log")
    ax.set_xlabel(exp.variable)
    ax.set_ylabel(etiqueta_y)
    ax.set_title(exp.descripcion + (" — memoria" if memoria else ""), fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(destino, dpi=120)
    plt.close(fig)
    return True


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Validación experimental: tiempo medido contra T(n).")
    p.add_argument("--salida", default="resultados_experimentos")
    p.add_argument("--rapido", action="store_true", help="tamaños pequeños (para probar)")
    p.add_argument("--semillas", type=int, default=3)
    p.add_argument("--repeticiones", type=int, default=3)
    p.add_argument("--solo", nargs="*", default=None, help="nombres de experimentos a correr")
    args = p.parse_args(argv)

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    elegidos = [e for e in EXPERIMENTOS if not args.solo or e.nombre in args.solo]
    todas, resumen, sin_graficas = [], [f"Validación experimental (código v{__version__})", ""], False
    for exp in elegidos:
        inicio = time.perf_counter()
        filas = correr(exp, args.rapido, args.semillas, args.repeticiones)
        todas += filas
        if not _graficar(exp, filas, salida / f"{exp.nombre}.png"):
            sin_graficas = True
        _graficar(exp, filas, salida / f"{exp.nombre}_memoria.png", memoria=True)
        resumen.append(f"{exp.nombre}: {exp.descripcion}")
        resumen.append(f"  T(n) = {exp.formula}; c ajustada = {filas[0]['c_ajustada']:.3e} ms por operación")
        resumen.append(f"  pendiente log-log: medida = {filas[0]['pendiente_log_log_medida']}, "
                       f"teórica = {filas[0]['pendiente_log_log_teorica']} (si son parecidas, el tiempo "
                       "crece como T; si la medida es menor, T es una cota superior holgada para estas instancias)")
        if exp.memoria:
            resumen.append(f"  memoria M(n) = {exp.formula_memoria}; pendiente log-log de la memoria medida = "
                           f"{filas[0]['pendiente_log_log_memoria']}")
        for f in filas:
            resumen.append(f"  {exp.variable} = {f['tamano']:>6}: tiempo = {f['tiempo_mediana_ms']:>12.4f} ms, "
                           f"T = {f['T_teorica']:>14,.0f}, tiempo/T = {f['cociente_tiempo_sobre_T']:.3e}, "
                           f"memoria = {f['memoria_pico_bytes']:>11,} B")
        resumen.append("")
        print(f"[OK] {exp.nombre} ({time.perf_counter() - inicio:.1f} s)")

    if not args.solo or "perdida_conjunto" in args.solo:
        inicio = time.perf_counter()
        filas_p = analisis_perdida_conjunto(args.rapido)
        with open(salida / "perdida_conjunto.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(filas_p[0]))
            w.writeheader()
            w.writerows(filas_p)
        _graficar_perdida(filas_p, salida / "perdida_conjunto.png")
        resumen.append("perdida_conjunto: Variante 2, reducción de tiempo perdida al auditar con el voraz "
                       f"({SEMILLAS_PERDIDA} instancias por tamaño, B = a* + Σc/2, leída de DP[n][·])")
        for f in filas_p:
            resumen.append(f"  n = {f['n']:>4}: a_v/a* medio = {f['exceso_auditoria_medio_av_sobre_aopt']}, "
                           f"pérdida media = {f['perdida_media']} (máx. {f['perdida_maxima']}, "
                           f"{f['perdida_relativa_media']:.1%} de la reducción óptima), con pérdida = "
                           f"{f['fraccion_con_perdida']:.0%}, la cota permite en promedio "
                           f"{f['perdida_media_permitida_por_la_cota']}; cumple la cota: {f['cumple_la_cota']}")
        resumen.append("")
        print(f"[OK] perdida_conjunto ({time.perf_counter() - inicio:.1f} s)")

    if not args.solo or "calidad_ponderada" in args.solo:
        filas_q = analisis_calidad_ponderada(args.rapido)
        _escribir_csv(filas_q, salida / "calidad_ponderada.csv")
        _graficar_calidad(filas_q, salida / "calidad_ponderada.png",
                          "Variante 1: costo del voraz / costo óptimo (enumeración)",
                          "razon_media_voraz_sobre_optimo", {"": filas_q}, cota="cota_H_minima")
        resumen.append("calidad_ponderada: Variante 1, costo del voraz contra el óptimo por enumeración "
                       f"({SEMILLAS_CALIDAD} instancias por tamaño, r = 8)")
        for f in filas_q:
            resumen.append(f"  n = {f['n']:>3}: razón media = {f['razon_media_voraz_sobre_optimo']}, máxima = "
                           f"{f['razon_maxima']}, óptimo en {f['fraccion_optima']:.0%}; H(d) mínima = "
                           f"{f['cota_H_minima']}, menor holgura = {f['holgura_minima_cota_menos_razon']}; "
                           f"cumple la cota: {f['cumple_la_cota']}")
        resumen.append("")
        print("[OK] calidad_ponderada")

    if not args.solo or "calidad_dag" in args.solo:
        filas_d = analisis_calidad_dag(args.rapido)
        _escribir_csv(filas_d, salida / "calidad_dag.csv")
        _graficar_calidad(filas_d, salida / "calidad_dag.png",
                          "Variantes 3 y 4: duración heurística / duración óptima",
                          "razon_media_heuristica_sobre_optimo",
                          {f" ({t})": [f for f in filas_d if f["flujo"] == t]
                           for t in ("serie_paralelo", "general")})
        resumen.append("calidad_dag: Variantes 3 y 4, heurística sobre la ruta crítica contra el óptimo por "
                       f"enumeración ({SEMILLAS_CALIDAD} instancias por tamaño, B = Σc/3)")
        for f in filas_d:
            resumen.append(f"  {f['flujo']:>14}, n = {f['n']:>3}: razón media = "
                           f"{f['razon_media_heuristica_sobre_optimo']}, máxima = {f['razon_maxima']}, óptimo en "
                           f"{f['fraccion_optima']:.0%}, logra en promedio "
                           f"{f['fraccion_media_de_la_reduccion_optima']:.0%} de la reducción óptima")
        resumen.append("")
        print("[OK] calidad_dag")

    campos = ["experimento", "tamano", "parametros", "T_teorica", "tiempo_mediana_ms", "tiempo_min_ms",
              "cociente_tiempo_sobre_T", "c_ajustada", "pendiente_log_log_medida", "pendiente_log_log_teorica",
              "memoria_pico_bytes", "M_teorica", "c_memoria_bytes_por_unidad", "pendiente_log_log_memoria"]
    with open(salida / "tiempos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(todas)
    (salida / "resumen.txt").write_text("\n".join(resumen), encoding="utf-8")
    if sin_graficas:
        print("[AVISO] matplotlib no está instalado: se escribió el CSV sin gráficas "
              "(pip install -r requirements-dev.txt)", file=sys.stderr)
    print(f"Resultados en {salida}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
