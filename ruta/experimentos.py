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
    caso = caso_desde_dict(generar_caso("e", n, 0, 0, 0, semilla, flujo="general"))
    inst = caso.aceleracion.con_presupuesto(_sumar_c(caso.aceleracion.etapas) // 2)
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
    Experimento("voraz_dag", "Variante 3: voraz sobre la ruta crítica (cota superior)",
                "n (etapas)", [25, 50, 100, 200, 400], [5, 10, 20, 40, 80],
                _voraz_dag, lambda p: p["n"] ** 2 * (p["n"] + p["m"]), "n²·(n+m)",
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
