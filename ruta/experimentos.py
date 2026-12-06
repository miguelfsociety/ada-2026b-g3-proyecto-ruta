"""Experimentos reproducibles de complejidad para las variantes del proyecto.

Las instancias se generan en memoria con semillas registradas. Solo se mide
la llamada al algoritmo; generación, calentamiento y escritura quedan fuera.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import random
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable

import matplotlib

matplotlib.use("Agg")

import matplotlib.image
import matplotlib.pyplot as plt

from . import aceleracion, auditoria, paralelo, presupuesto_conjunto
from .modelos import (
    Etapa,
    InstanciaAceleracion,
    InstanciaAuditoria,
    InstanciaParalelo,
    InstanciaPresupuestoConjunto,
)

MEDICIONES_CSV = "mediciones.csv"
RESUMEN_CSV = "resumen.csv"

_COLUMNAS_MEDICIONES = [
    "experimento",
    "algoritmo",
    "n",
    "semilla",
    "repeticion",
    "tiempo_ms",
    "tiempo_generacion_ms",
    "complejidad_teorica_operaciones",
    "parametros_json",
]
_COLUMNAS_RESUMEN = [
    "experimento",
    "algoritmo",
    "n",
    "repeticiones",
    "tiempo_mediana_ms",
    "tiempo_q1_ms",
    "tiempo_q3_ms",
    "tiempo_min_ms",
    "tiempo_max_ms",
    "tiempo_generacion_ms",
    "complejidad_teorica_operaciones",
    "parametros_json",
]


def _generar_aceleracion(n: int, semilla: int, presupuesto: int) -> InstanciaAceleracion:
    rng = random.Random(semilla)
    etapas = []
    for i in range(n):
        duracion = rng.randint(10, 40)
        etapas.append(Etapa(duracion, rng.randint(8, 14), rng.randint(0, duracion), f"E{i + 1:03}"))
    return InstanciaAceleracion(etapas, presupuesto)


def _generar_auditoria(
    n: int, r: int, semilla: int, probabilidad: float
) -> InstanciaAuditoria:
    rng = random.Random(semilla)
    conjuntos = [set() for _ in range(n)]
    for categoria in range(r):
        conjuntos[categoria].add(categoria)
    for conjunto in conjuntos:
        for categoria in range(r):
            if rng.random() < probabilidad:
                conjunto.add(categoria)
    return InstanciaAuditoria(
        categorias=[f"R{i + 1:02}" for i in range(r)],
        interacciones=[frozenset(c) for c in conjuntos],
        nombres_interacciones=[f"I{i + 1:03}" for i in range(n)],
    )


def _generar_v2(
    n: int, r: int, semilla: int, presupuesto: int
) -> InstanciaPresupuestoConjunto:
    rng = random.Random(semilla)
    etapas = []
    conjuntos = [set() for _ in range(n)]
    for categoria in range(r):
        conjuntos[categoria].add(categoria)
    for conjunto in conjuntos:
        for categoria in range(r):
            if rng.random() < 0.25:
                conjunto.add(categoria)
    for i in range(n):
        duracion = rng.randint(10, 35)
        etapas.append(Etapa(duracion, rng.randint(1, 5), rng.randint(0, duracion), f"E{i + 1:03}"))
    auditorias = InstanciaAuditoria(
        categorias=[f"R{i + 1:02}" for i in range(r)],
        interacciones=[frozenset(c) for c in conjuntos],
        nombres_interacciones=[etapa.nombre for etapa in etapas],
        costos_interacciones=[rng.randint(1, 2) for _ in range(n)],
    )
    return InstanciaPresupuestoConjunto(etapas, auditorias, presupuesto)


def _generar_v3(
    n: int, semilla: int, presupuesto: int, densidad_objetivo: float
) -> InstanciaParalelo:
    rng = random.Random(semilla)
    etapas = []
    for i in range(n):
        duracion = rng.randint(8, 30)
        etapas.append(Etapa(duracion, rng.randint(1, 9), rng.randint(0, duracion), f"E{i + 1:03}"))

    cadena = [(f"E{i:03}", f"E{i + 1:03}") for i in range(1, n)]
    candidatos = [
        (f"E{i:03}", f"E{j:03}")
        for i in range(1, n + 1)
        for j in range(i + 2, n + 1)
    ]
    max_aristas = n * (n - 1) // 2
    aristas_objetivo = max(n - 1, round(densidad_objetivo * max_aristas))
    extras = rng.sample(candidatos, aristas_objetivo - len(cadena))
    return InstanciaParalelo(etapas, cadena + extras, presupuesto)


def _medir(
    experimento: str,
    algoritmo: str,
    n: int,
    semilla: int,
    tiempo_generacion_ms: float,
    parametros: dict,
    complejidad: int,
    funcion: Callable[[], object],
    repeticiones: int,
) -> list[dict]:
    funcion()
    filas = []
    for repeticion in range(1, repeticiones + 1):
        inicio = time.perf_counter()
        funcion()
        tiempo_ms = (time.perf_counter() - inicio) * 1000.0
        filas.append({
            "experimento": experimento,
            "algoritmo": algoritmo,
            "n": n,
            "semilla": semilla,
            "repeticion": repeticion,
            "tiempo_ms": tiempo_ms,
            "tiempo_generacion_ms": tiempo_generacion_ms,
            "complejidad_teorica_operaciones": complejidad,
            "parametros_json": json.dumps(parametros, sort_keys=True, separators=(",", ":")),
        })
    return filas


def _medir_generacion(generador: Callable[[], object]) -> tuple[object, float]:
    inicio = time.perf_counter()
    instancia = generador()
    return instancia, (time.perf_counter() - inicio) * 1000.0


def _ejecutar_experimentos(semilla_base: int, repeticiones: int) -> list[dict]:
    filas: list[dict] = []
    r_auditoria = 8
    probabilidad_auditoria = 0.25
    presupuesto_aceleracion = 80
    presupuesto_v2 = 36
    presupuesto_v3 = 20
    densidad_v3 = 0.40

    for n in (16, 32, 48, 64, 80):
        semilla = semilla_base + 1000 + n
        inst, t_generacion = _medir_generacion(
            lambda n=n, semilla=semilla: _generar_aceleracion(
                n, semilla, presupuesto_aceleracion
            )
        )
        presupuesto_efectivo = min(presupuesto_aceleracion, sum(e.c for e in inst.etapas))
        parametros = {
            "presupuesto": presupuesto_aceleracion,
            "presupuesto_efectivo": presupuesto_efectivo,
        }
        filas.extend(_medir(
            "aceleracion",
            "aceleracion_dp",
            n,
            semilla,
            t_generacion,
            parametros,
            n * presupuesto_efectivo,
            lambda inst=inst: aceleracion.resolver(inst),
            repeticiones,
        ))

    for n in (16, 32, 48, 64, 80):
        semilla = semilla_base + 2000 + n
        inst, t_generacion = _medir_generacion(
            lambda n=n, semilla=semilla: _generar_auditoria(
                n, r_auditoria, semilla, probabilidad_auditoria
            )
        )
        parametros = {
            "r": r_auditoria,
            "probabilidad_cobertura": probabilidad_auditoria,
            "instancia_compartida_con_exacto": True,
        }
        filas.extend(_medir(
            "auditoria_voraz",
            "auditoria_voraz",
            n,
            semilla,
            t_generacion,
            parametros,
            n * r_auditoria * min(n, r_auditoria),
            lambda inst=inst: auditoria.voraz(inst),
            repeticiones,
        ))
        filas.extend(_medir(
            "auditoria_exacta",
            "auditoria_exacta_dp_mascaras",
            n,
            semilla,
            t_generacion,
            parametros,
            n * (1 << r_auditoria),
            lambda inst=inst: auditoria.exacta_por_categorias(inst),
            repeticiones,
        ))

    for n in (8, 12, 16, 20, 24):
        semilla = semilla_base + 3000 + n
        inst, t_generacion = _medir_generacion(
            lambda n=n, semilla=semilla: _generar_v2(
                n, 6, semilla, presupuesto_v2
            )
        )
        parametros = {"r": 6, "presupuesto": presupuesto_v2}
        filas.extend(_medir(
            "variante_2",
            "variante_2_dp_conjunta",
            n,
            semilla,
            t_generacion,
            parametros,
            n * (presupuesto_v2 + 1) * (1 << 6),
            lambda inst=inst: presupuesto_conjunto.resolver(inst),
            repeticiones,
        ))

    for n in (6, 8, 10, 12, 14):
        semilla = semilla_base + 4000 + n
        inst, t_generacion = _medir_generacion(
            lambda n=n, semilla=semilla: _generar_v3(
                n, semilla, presupuesto_v3, densidad_v3
            )
        )
        m = len(inst.dependencias)
        densidad_real = m / (n * (n - 1) / 2)
        referencia_v3 = paralelo.resolver(inst)
        parametros = {
            "presupuesto": presupuesto_v3,
            "densidad_objetivo_dag": densidad_v3,
            "densidad_real_dag": densidad_real,
            "m": m,
            "combinaciones_factibles": (
                referencia_v3.traza["combinaciones_factibles_evaluadas"]
            ),
            "combinaciones_totales": referencia_v3.traza["combinaciones_totales"],
        }
        filas.extend(_medir(
            "variante_3",
            "variante_3_enumeracion_dag",
            n,
            semilla,
            t_generacion,
            parametros,
            (1 << n) * (n + m),
            lambda inst=inst: paralelo.resolver(inst),
            repeticiones,
        ))
    return filas


def _resumir(filas: list[dict]) -> list[dict]:
    grupos: dict[tuple[str, str, int], list[dict]] = defaultdict(list)
    for fila in filas:
        grupos[(fila["experimento"], fila["algoritmo"], fila["n"])].append(fila)

    resumen = []
    for (experimento, algoritmo, n), grupo in sorted(grupos.items()):
        tiempos = [fila["tiempo_ms"] for fila in grupo]
        q1, q3 = statistics.quantiles(tiempos, n=4, method="inclusive")[::2]
        primero = grupo[0]
        resumen.append({
            "experimento": experimento,
            "algoritmo": algoritmo,
            "n": n,
            "repeticiones": len(grupo),
            "tiempo_mediana_ms": statistics.median(tiempos),
            "tiempo_q1_ms": q1,
            "tiempo_q3_ms": q3,
            "tiempo_min_ms": min(tiempos),
            "tiempo_max_ms": max(tiempos),
            "tiempo_generacion_ms": primero["tiempo_generacion_ms"],
            "complejidad_teorica_operaciones": primero["complejidad_teorica_operaciones"],
            "parametros_json": primero["parametros_json"],
        })
    return resumen


def _guardar_csv(ruta: Path, columnas: list[str], filas: list[dict]) -> None:
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas, extrasaction="raise")
        escritor.writeheader()
        escritor.writerows(filas)


def _graficar(resumen: list[dict], salida: Path) -> list[Path]:
    definiciones = {
        "aceleracion": (
            "Aceleración: programación dinámica",
            "O(n·B′), B′ fijo",
            "B′ constante; tiempo O(n·B′)",
            "aceleracion.png",
        ),
        "auditoria_voraz": (
            "Auditoría voraz de cobertura",
            "O(n·r·min(n,r)); aquí n ≥ r, por tanto O(n·r²)",
            "r y densidad de cobertura constantes",
            "auditoria_voraz.png",
        ),
        "auditoria_exacta": (
            "Auditoría exacta por máscaras de categorías",
            "O(n·2ʳ)",
            "r constante; DP exacta de cobertura mínima",
            "auditoria_exacta.png",
        ),
        "variante_2": (
            "Variante 2: presupuesto conjunto",
            "O(n·(B+1)·2ʳ), cota superior",
            "B y r constantes; DP dispersa por estados alcanzables",
            "variante_2.png",
        ),
        "variante_3": (
            "Variante 3: enumeración de aceleraciones en DAG",
            "O(2ⁿ·(n+m))",
            "densidad objetivo del DAG constante; m registrado",
            "variante_3.png",
        ),
    }
    generadas = []
    for experimento, (titulo, complejidad, parametros, nombre) in definiciones.items():
        puntos = [fila for fila in resumen if fila["experimento"] == experimento]
        if len(puntos) < 5:
            raise RuntimeError(f"{experimento} tiene menos de cinco tamaños medidos")
        xs = [fila["n"] for fila in puntos]
        medianas = [fila["tiempo_mediana_ms"] for fila in puntos]
        errores = [
            [mediana - fila["tiempo_q1_ms"] for mediana, fila in zip(medianas, puntos)],
            [fila["tiempo_q3_ms"] - mediana for mediana, fila in zip(medianas, puntos)],
        ]
        teoria = [fila["complejidad_teorica_operaciones"] for fila in puntos]
        teoria_normalizada = [valor / teoria[0] for valor in teoria]

        figura, eje_tiempo = plt.subplots(figsize=(8.5, 5.2), constrained_layout=True)
        eje_tiempo.errorbar(
            xs,
            medianas,
            yerr=errores,
            fmt="o-",
            capsize=4,
            linewidth=1.8,
            label="Medición real: mediana e intervalo Q1–Q3",
            color="#1769aa",
        )
        eje_tiempo.set_xlabel("Tamaño de entrada n")
        eje_tiempo.set_ylabel("Tiempo medido (ms)")
        eje_tiempo.set_title(f"{titulo}\n{parametros}")
        eje_tiempo.set_xticks(xs)
        eje_tiempo.grid(True, linestyle=":", alpha=0.65)

        eje_teoria = eje_tiempo.twinx()
        eje_teoria.plot(
            xs,
            teoria_normalizada,
            linestyle="--",
            marker="s",
            color="#d1495b",
            label=f"Referencia teórica normalizada: {complejidad}",
        )
        eje_teoria.set_ylabel(
            "Referencia teórica normalizada (relativa; no es tiempo)"
        )
        lineas_1, etiquetas_1 = eje_tiempo.get_legend_handles_labels()
        lineas_2, etiquetas_2 = eje_teoria.get_legend_handles_labels()
        eje_tiempo.legend(lineas_1 + lineas_2, etiquetas_1 + etiquetas_2, loc="best", fontsize=8)
        ruta_png = salida / nombre
        figura.savefig(ruta_png, dpi=160)
        plt.close(figura)
        imagen = matplotlib.image.imread(ruta_png)
        if imagen.ndim < 2 or not imagen.shape[0] or not imagen.shape[1]:
            raise RuntimeError(f"la imagen PNG no se pudo abrir correctamente: {ruta_png}")
        generadas.append(ruta_png)
    return generadas


def _escribir_informe(
    ruta: Path,
    resumen: list[dict],
    semilla_base: int,
    repeticiones: int,
    pngs: list[Path],
) -> None:
    por_experimento: dict[str, list[dict]] = defaultdict(list)
    for fila in resumen:
        por_experimento[fila["experimento"]].append(fila)
    v3_por_n = {fila["n"]: fila for fila in por_experimento["variante_3"]}
    v3_n12 = v3_por_n[12]
    v3_n14 = v3_por_n[14]
    v3_factibles_12 = json.loads(v3_n12["parametros_json"])["combinaciones_factibles"]
    v3_factibles_14 = json.loads(v3_n14["parametros_json"])["combinaciones_factibles"]
    v3_totales_12 = json.loads(v3_n12["parametros_json"])["combinaciones_totales"]
    v3_totales_14 = json.loads(v3_n14["parametros_json"])["combinaciones_totales"]
    descripciones = {
        "aceleracion": (
            "La DP de aceleración mide n variable con B′ controlado. "
            "La referencia usa n·B′; la tabla completa y la reconstrucción forman "
            "parte de la llamada medida."
        ),
        "auditoria_voraz": (
            "La cobertura clásica mide n interacciones con r=8 y densidad de "
            "cobertura controlada. Su cota documentada es O(n·r·min(n,r)); dado "
            "que n≥r en este experimento, la referencia se reduce a O(n·r²)."
        ),
        "auditoria_exacta": (
            "La DP de auditoría mide la misma instancia de cobertura que el voraz. "
            "Con r=8 fijo, recorre máscaras y transiciones según Θ(n·2ʳ)."
        ),
        "variante_2": (
            "La Variante 2 mide la DP conjunta con B=36 y r=6 constantes. "
            "O(n·(B+1)·2ʳ) es una cota superior de tiempo; la "
            "implementación usa diccionarios de estados alcanzables y cuatro acciones."
        ),
        "variante_3": (
            "La Variante 3 mide la enumeración exacta de aceleraciones para DAGs "
            "con densidad objetivo 0.40; m real se registra por tamaño. La referencia "
            "teórica es O(2ⁿ·(n+m)). El código evita evaluar la ruta crítica de "
            f"selecciones que exceden el presupuesto. En esta semilla, n=12 tiene "
            f"{v3_factibles_12:,} selecciones factibles y n=14 tiene "
            f"{v3_factibles_14:,}; por eso la mediana medida cambia de "
            f"{v3_n12['tiempo_mediana_ms']:.3f} ms a "
            f"{v3_n14['tiempo_mediana_ms']:.3f} ms aunque la referencia teórica "
            "aumenta. Los tamaños se limitan a n≤14."
        ),
    }
    nombres = {
        "aceleracion": "aceleracion.png",
        "auditoria_voraz": "auditoria_voraz.png",
        "auditoria_exacta": "auditoria_exacta.png",
        "variante_2": "variante_2.png",
        "variante_3": "variante_3.png",
    }
    lineas = [
        "# Informe de experimentos de complejidad",
        "",
        f"- Fecha de ejecución: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"- Python: {platform.python_version()}",
        f"- Matplotlib: {matplotlib.__version__}",
        f"- Plataforma: {platform.platform()}",
        f"- Semilla base: `{semilla_base}`",
        f"- Repeticiones medidas por tamaño: {repeticiones}; calentamientos: 1.",
        "- Las instancias se generaron en memoria antes de medir. El CSV registra "
        "por separado el tiempo de generación; no se incluyeron archivos ni impresión.",
        "- Unidad de las mediciones: milisegundos de `time.perf_counter()`.",
        "- Las líneas de referencia de las gráficas son cocientes teóricos normalizados "
        "a 1 en el primer tamaño, sobre un eje secundario sin unidad. No son tiempos "
        "medidos ni se presentan como tales.",
        "",
        "## Resultados resumidos",
        "",
        "| Experimento | n | Mediana (ms) | Q1–Q3 (ms) | Referencia teórica (operaciones) |",
        "|---|---:|---:|---:|---:|",
    ]
    for fila in resumen:
        lineas.append(
            f"| {fila['experimento']} | {fila['n']} | "
            f"{fila['tiempo_mediana_ms']:.6f} | "
            f"{fila['tiempo_q1_ms']:.6f}–{fila['tiempo_q3_ms']:.6f} | "
            f"{fila['complejidad_teorica_operaciones']} |"
        )
    lineas.extend(["", "## Metodología y gráficas", ""])
    for experimento, descripcion in descripciones.items():
        lineas.extend([
            f"### {experimento}",
            "",
            descripcion,
            "",
            f"![{experimento}]({nombres[experimento]})",
            "",
        ])
    lineas.extend([
        "## Observaciones de estos datos",
        "",
    ])
    for experimento, puntos in por_experimento.items():
        primero, ultimo = puntos[0], puntos[-1]
        lineas.append(
            f"- {experimento}: para n={primero['n']}→{ultimo['n']}, la mediana "
            f"cambió de {primero['tiempo_mediana_ms']:.3f} ms a "
            f"{ultimo['tiempo_mediana_ms']:.3f} ms."
        )
    lineas.extend([
        f"- V3: calculó la ruta crítica para {v3_factibles_12:,} de "
        f"{v3_totales_12:,} subconjuntos con n=12 y para {v3_factibles_14:,} de "
        f"{v3_totales_14:,} con n=14. Esto ayuda a explicar la variación de tiempos "
        "bajo el mismo presupuesto, pero no cambia la cota del peor caso.",
        "",
        "## Limitaciones",
        "",
        "- Las mediciones no tienen que crecer monótonamente. En V3 se examinan todos "
        "los subconjuntos, pero solo los factibles evalúan la ruta crítica; la fracción "
        "factible depende de los costos aleatorios y del presupuesto. Los conteos de "
        "esta ejecución se muestran arriba.",
        "- Son mediciones de una máquina y una ejecución; el entorno, el intérprete, "
        "el recolector y la carga del sistema afectan los tiempos.",
        "- Las instancias son sintéticas y deterministas para una semilla y versión "
        "de Python dadas. No representan todos los casos posibles.",
        "- En V2 la tabla dispersa puede explorar muchos menos estados que la cota "
        "densa; el CSV registra la fórmula teórica, no un contador de operaciones.",
        "- En V3 se evita superar n=14 para mantener un tiempo razonable. La densidad "
        "objetivo se mantiene, pero m cambia con n.",
        "- La tendencia empírica no demuestra formalmente una complejidad asintótica; "
        "las cotas se justifican por la implementación y el análisis del código.",
        "",
        "## Reproducción",
        "",
        "```powershell",
        ".\\.venv\\Scripts\\python.exe -m ruta.experimentos "
        "--salida resultados_experimentales --semilla "
        f"{semilla_base} --repeticiones {repeticiones}",
        "```",
        "",
        f"Archivos PNG verificados: {', '.join(p.name for p in pngs)}.",
        "",
    ])
    ruta.write_text("\n".join(lineas), encoding="utf-8")


def ejecutar(salida: Path, semilla: int, repeticiones: int) -> None:
    if repeticiones < 3:
        raise ValueError("se requieren al menos 3 repeticiones para estimar dispersión")
    salida.mkdir(parents=True, exist_ok=True)
    filas = _ejecutar_experimentos(semilla, repeticiones)
    resumen = _resumir(filas)
    if not filas or any(fila["tiempo_ms"] <= 0 for fila in filas):
        raise RuntimeError("se encontraron mediciones ausentes o no positivas")
    if len({fila["n"] for fila in resumen if fila["experimento"] == "aceleracion"}) < 5:
        raise RuntimeError("cada experimento debe incluir al menos cinco tamaños")
    for experimento in {fila["experimento"] for fila in resumen}:
        if len({fila["n"] for fila in resumen if fila["experimento"] == experimento}) < 5:
            raise RuntimeError(f"{experimento} tiene menos de cinco tamaños")

    _guardar_csv(salida / MEDICIONES_CSV, _COLUMNAS_MEDICIONES, filas)
    _guardar_csv(salida / RESUMEN_CSV, _COLUMNAS_RESUMEN, resumen)
    config = {
        "fecha_generacion": datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "plataforma": platform.platform(),
        "semilla_base": semilla,
        "repeticiones": repeticiones,
        "calentamientos_por_instancia": 1,
        "unidad_tiempo": "ms",
        "reloj": "time.perf_counter",
        "generacion_fuera_de_la_medicion_del_algoritmo": True,
        "series_teoricas_son_tiempos_medidos": False,
        "experimentos": {
            "aceleracion": {
                "n": [16, 32, 48, 64, 80],
                "B": 80,
                "B_efectivo_controlado": True,
                "generacion": {"duracion": [10, 40], "costo": [8, 14], "reduccion": "[0, duracion]"},
            },
            "auditoria_voraz": {
                "n": [16, 32, 48, 64, 80], "r": 8, "densidad_cobertura": 0.25,
                "generacion": "cada riesgo garantizado por un singleton en las primeras r interacciones",
                "complejidad": "O(n*r*min(n,r)); para n>=r, O(n*r^2)",
            },
            "auditoria_exacta": {
                "n": [16, 32, 48, 64, 80], "r": 8,
                "generacion": "misma instancia que auditoria_voraz para cada n y semilla",
                "complejidad": "Theta(n*2^r)",
            },
            "variante_2": {
                "n": [8, 12, 16, 20, 24], "B": 36, "r": 6,
                "generacion": {
                    "riesgos": "un singleton por riesgo entre las primeras r etapas y cobertura aleatoria p=0.25",
                    "costo_auditoria": [1, 2],
                    "duracion": [10, 35],
                    "costo_aceleracion": [1, 5],
                },
                "complejidad": "O(n*(B+1)*2^r), cota superior; DP dispersa",
            },
            "variante_3": {
                "n": [6, 8, 10, 12, 14], "B": 20,
                "densidad_objetivo_dag": 0.40,
                "generacion": "cadena obligatoria más aristas adicionales elegidas con semilla hasta densidad objetivo",
                "duracion": [8, 30],
                "costo_aceleracion": [1, 9],
                "complejidad": "O(2^n*(n+m))",
            },
        },
        "desplazamientos_semilla": {
            "aceleracion": 1000,
            "auditoria_voraz_y_exacta": 2000,
            "variante_2": 3000,
            "variante_3": 4000,
        },
        "semilla_por_instancia": "semilla_base + desplazamiento_de_experimento + n",
        "columnas_complejidad": (
            "Conteo analítico de referencia para graficar tendencia; no es un "
            "contador instrumentado ni un tiempo."
        ),
    }
    (salida / "configuracion.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    pngs = _graficar(resumen, salida)
    _escribir_informe(salida / "informe.md", resumen, semilla, repeticiones, pngs)

    with (salida / MEDICIONES_CSV).open(newline="", encoding="utf-8") as archivo:
        datos_leidos = list(csv.DictReader(archivo))
    if len(datos_leidos) != len(filas) or any(
        not all(valor != "" for valor in fila.values()) for fila in datos_leidos
    ):
        raise RuntimeError("el CSV de mediciones tiene filas incompletas")
    if len(pngs) != 5:
        raise RuntimeError("no se generó una gráfica PNG por experimento")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Mide algoritmos y genera gráficas experimentales reproducibles."
    )
    parser.add_argument("--salida", default="resultados_experimentales")
    parser.add_argument("--semilla", type=int, default=20261205)
    parser.add_argument("--repeticiones", type=int, default=5)
    args = parser.parse_args(argv)
    if args.repeticiones < 3:
        parser.error("--repeticiones debe ser al menos 3")
    ejecutar(Path(args.salida), args.semilla, args.repeticiones)
    print(f"Experimentos guardados en {Path(args.salida).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
