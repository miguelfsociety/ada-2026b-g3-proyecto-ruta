"""Validación experimental: tiempo medido contra la función de eficiencia T(n).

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

Salida en la carpeta indicada:
    tiempos.csv           una fila por experimento y tamaño
    resumen.txt           constante ajustada y cocientes por experimento
    <experimento>.png     tiempo medido y c·T(n) contra n (si hay matplotlib)
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
import sys
import time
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


def _sumar_c(etapas) -> int:
    return sum(e.c for e in etapas)


# ---------------------------------------------------------------- preparación de instancias

def _mochila(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", n, 400, 0, 0, semilla))
    inst = caso.aceleracion
    Bef = min(inst.presupuesto, _sumar_c(inst.etapas))
    return (lambda: aceleracion.resolver(inst)), {"n": n, "B_efectivo": Bef}


def _ruta_mas_larga(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", n, 0, 0, 0, semilla, flujo="general", grado=3))
    inst = caso.aceleracion
    est = grafo.estructura(inst)
    return (lambda: grafo.ruta_mas_larga(inst, frozenset(), est)), {"n": n, "m": inst.m}


def _serie_paralelo(n: int, semilla: int):
    caso = caso_desde_dict(generar_caso("e", n, 40, 0, 0, semilla, flujo="serie_paralelo"))
    inst = caso.aceleracion
    Bef = min(inst.presupuesto, _sumar_c(inst.etapas))
    return (lambda: grafo.exacta_serie_paralelo(inst)), {"n": n, "m": inst.m, "B_efectivo": Bef}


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


EXPERIMENTOS = [
    Experimento("mochila_cadena", "Parte 1: programación dinámica (Mochila 0/1) en una cadena",
                "n (etapas)", [100, 200, 400, 800, 1600], [10, 20, 40, 80, 160],
                _mochila, lambda p: p["n"] * (p["B_efectivo"] + 1), "n·(B'+1)"),
    Experimento("ruta_mas_larga_dag", "Variante 3: ruta más larga en el DAG (orden topológico)",
                "n (etapas)", [2000, 4000, 8000, 16000, 32000], [100, 200, 400, 800, 1600],
                _ruta_mas_larga, lambda p: p["n"] + p["m"], "n + m"),
    Experimento("serie_paralelo_dag", "Variante 3: programación dinámica serie-paralelo (sin cruces)",
                "n (etapas)", [20, 40, 80, 160, 320], [5, 10, 20, 40, 80],
                _serie_paralelo, lambda p: (p["n"] + p["m"]) * (p["B_efectivo"] + 1) ** 2, "(n+m)·(B'+1)²"),
    Experimento("fuerza_bruta_dag", "Variante 3: fuerza bruta en un DAG con cruces",
                "n (etapas)", [8, 10, 12, 14, 16], [4, 5, 6, 7, 8],
                _fuerza_bruta_dag, lambda p: 2 ** p["n"] * (p["n"] + p["m"]), "2^n·(n+m)", escala_log=True),
    Experimento("voraz_dag", "Variante 3: voraz sobre la ruta crítica (cota superior)",
                "n (etapas)", [25, 50, 100, 200, 400], [5, 10, 20, 40, 80],
                _voraz_dag, lambda p: p["n"] ** 2 * (p["n"] + p["m"]), "n²·(n+m)"),
    Experimento("voraz_ponderado", "Variante 1: voraz de cobertura ponderada (n = r)",
                "n = r", [50, 100, 200, 400, 800], [5, 10, 20, 40, 80],
                _voraz_ponderado, lambda p: p["n"] * p["r"] * min(p["n"], p["r"]), "n·r·mín(n, r)"),
    Experimento("exacta_ponderada_categorias", "Variante 1: cobertura de costo mínimo por subconjuntos de categorías",
                "r (categorías)", [8, 10, 12, 14, 16], [3, 4, 5, 6, 7],
                _exacta_ponderada, lambda p: p["n"] * 2 ** p["r"], "n·2^r", escala_log=True),
    Experimento("presupuesto_conjunto", "Variante 2: cobertura mínima + mochila con lo que sobra (r = 10, B = 300)",
                "n (etapas = interacciones)", [50, 100, 200, 400, 800], [5, 10, 20, 40, 80],
                _conjunto, lambda p: p["n"] * 2 ** p["r"] + p["n"] * p["B"], "n·2^r + n·B"),
]


def _medir(funcion: Callable[[], object], repeticiones: int) -> float:
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append((time.perf_counter() - inicio) * 1000.0)
    return statistics.median(tiempos)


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
        medidas, teorias, parametros = [], [], {}
        for s in range(1, semillas + 1):
            funcion, parametros = exp.preparar(tam, s)
            medidas.append(_medir(funcion, repeticiones))
            teorias.append(exp.teoria(parametros))
        filas.append({"experimento": exp.nombre, "tamano": tam,
                      "parametros": "; ".join(f"{k}={v}" for k, v in parametros.items()),
                      "T_teorica": statistics.median(teorias),
                      "tiempo_mediana_ms": round(statistics.median(medidas), 6),
                      "tiempo_min_ms": round(min(medidas), 6)})
    num = sum(f["tiempo_mediana_ms"] * f["T_teorica"] for f in filas)
    den = sum(f["T_teorica"] ** 2 for f in filas)
    c = num / den if den else 0.0
    pend_medida = _pendiente([f["tamano"] for f in filas], [f["tiempo_mediana_ms"] for f in filas])
    pend_teorica = _pendiente([f["tamano"] for f in filas], [f["T_teorica"] for f in filas])
    for f in filas:
        f["c_ajustada"] = c
        f["pendiente_log_log_medida"] = pend_medida
        f["pendiente_log_log_teorica"] = pend_teorica
        f["cociente_tiempo_sobre_T"] = f["tiempo_mediana_ms"] / f["T_teorica"] if f["T_teorica"] else ""
    return filas


def _graficar(exp: Experimento, filas: list[dict], destino: Path) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    x = [f["tamano"] for f in filas]
    y = [f["tiempo_mediana_ms"] for f in filas]
    c = filas[0]["c_ajustada"]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(x, y, "o", color="#1f5aa6", label="tiempo medido (mediana)")
    ax.plot(x, [c * f["T_teorica"] for f in filas], "-", color="#d1495b",
            label=f"c·T(n), T(n) = {exp.formula}")
    if exp.escala_log:
        ax.set_yscale("log")
    ax.set_xlabel(exp.variable)
    ax.set_ylabel("tiempo (ms)")
    ax.set_title(exp.descripcion, fontsize=10)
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
        resumen.append(f"{exp.nombre}: {exp.descripcion}")
        resumen.append(f"  T(n) = {exp.formula}; c ajustada = {filas[0]['c_ajustada']:.3e} ms por operación")
        resumen.append(f"  pendiente log-log: medida = {filas[0]['pendiente_log_log_medida']}, "
                       f"teórica = {filas[0]['pendiente_log_log_teorica']} (si son parecidas, el tiempo "
                       "crece como T; si la medida es menor, T es una cota superior holgada para estas instancias)")
        for f in filas:
            resumen.append(f"  {exp.variable} = {f['tamano']:>6}: tiempo = {f['tiempo_mediana_ms']:>12.4f} ms, "
                           f"T = {f['T_teorica']:>14,.0f}, tiempo/T = {f['cociente_tiempo_sobre_T']:.3e}")
        resumen.append("")
        print(f"[OK] {exp.nombre} ({time.perf_counter() - inicio:.1f} s)")

    campos = ["experimento", "tamano", "parametros", "T_teorica", "tiempo_mediana_ms", "tiempo_min_ms",
              "cociente_tiempo_sobre_T", "c_ajustada", "pendiente_log_log_medida", "pendiente_log_log_teorica"]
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
