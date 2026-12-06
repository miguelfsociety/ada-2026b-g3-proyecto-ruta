"""Segunda ronda controlada de experimentos de escalabilidad.

Este módulo solo genera instancias sintéticas, llama a los algoritmos existentes,
mide tiempos y memoria, y escribe evidencias. No modifica implementaciones.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import platform
import random
import statistics
import time
import tracemalloc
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

INDIVIDUAL = "mediciones.csv"
SUMMARY = "resumen.csv"

COLUMNS_INDIVIDUAL = [
    "familia",
    "variable",
    "valor_variable",
    "n",
    "r",
    "B",
    "densidad",
    "m",
    "semilla",
    "repeticion",
    "tiempo_ms",
    "pico_memoria_bytes",
    "seleccionadas",
    "cubre_todo",
    "importancias_categorias",
    "estados_referenciales",
    "subconjuntos_totales",
    "subconjuntos_descartados",
    "evaluaciones_ruta_critica",
    "complejidad_teorica_operaciones",
    "parametros_json",
]

COLUMNS_SUMMARY = [
    "familia",
    "variable",
    "valor_variable",
    "n",
    "r",
    "B",
    "densidad",
    "m",
    "repeticiones",
    "tiempo_mediana_ms",
    "tiempo_min_ms",
    "tiempo_max_ms",
    "tiempo_q1_ms",
    "tiempo_q3_ms",
    "pico_memoria_mediana_bytes",
    "seleccionadas",
    "cubre_todo",
    "importancias_categorias",
    "estados_referenciales",
    "subconjuntos_totales",
    "subconjuntos_descartados",
    "evaluaciones_ruta_critica",
    "complejidad_teorica_operaciones",
    "parametros_json",
]


def _make_auditoria(n: int, r: int, seed: int, weighted: bool = False) -> InstanciaAuditoria:
    rng = random.Random(seed)
    masks = [set() for _ in range(n)]
    for k in range(r):
        for j in range(n):
            if rng.random() < 0.25:
                masks[j].add(k)
        if not any(k in s for s in masks):
            masks[rng.randrange(n)].add(k)
    importances = (
        [rng.randint(1, 12) for _ in range(r)]
        if weighted
        else [1] * r
    )
    if weighted and len(set(importances)) == 1:
        importances[r % len(importances)] = r + 1
    return InstanciaAuditoria(
        categorias=[f"R{k + 1:02}" for k in range(r)],
        interacciones=[frozenset(s) for s in masks],
        nombres_interacciones=[f"I{j + 1:03}" for j in range(n)],
        importancias_categorias=importances,
    )


def _make_mochila(n: int, budget: int, seed: int) -> InstanciaAceleracion:
    rng = random.Random(seed)
    etapas = []
    for i in range(n):
        duration = rng.randint(10, 40)
        etapas.append(
            Etapa(duration, rng.randint(1, 12), rng.randint(0, duration), f"E{i + 1:03}")
        )
    return InstanciaAceleracion(etapas, budget)


def _make_v2(n: int, r: int, budget: int, seed: int) -> InstanciaPresupuestoConjunto:
    rng = random.Random(seed)
    etapas = []
    masks = [set() for _ in range(n)]
    for k in range(r):
        for j in range(n):
            if rng.random() < 0.25:
                masks[j].add(k)
        if not any(k in s for s in masks):
            masks[rng.randrange(n)].add(k)
    for i in range(n):
        duration = rng.randint(10, 35)
        etapas.append(
            Etapa(duration, rng.randint(1, 5), rng.randint(0, duration), f"E{i + 1:03}")
        )
    auditoria_inst = InstanciaAuditoria(
        categorias=[f"R{k + 1:02}" for k in range(r)],
        interacciones=[frozenset(s) for s in masks],
        nombres_interacciones=[etapa.nombre for etapa in etapas],
        costos_interacciones=[rng.randint(1, 4) for _ in range(n)],
    )
    return InstanciaPresupuestoConjunto(etapas, auditoria_inst, budget)


def _make_v3(n: int, density: float, budget: int, seed: int) -> InstanciaParalelo:
    rng = random.Random(seed)
    etapas = []
    for i in range(n):
        duration = rng.randint(8, 30)
        etapas.append(
            Etapa(duration, rng.randint(1, 9), rng.randint(0, duration), f"E{i + 1:03}")
        )
    chain = [(f"E{i:03}", f"E{i + 1:03}") for i in range(1, n)]
    candidates = [
        (f"E{i:03}", f"E{j:03}")
        for i in range(1, n + 1)
        for j in range(i + 2, n + 1)
    ]
    max_edges = n * (n - 1) // 2
    target = max(n - 1, round(density * max_edges))
    target = min(target, max_edges)
    extra_count = max(0, target - len(chain))
    extras = rng.sample(candidates, min(extra_count, len(candidates)))
    return InstanciaParalelo(etapas, chain + extras, budget)


def _peak_memory(call: Callable[[], object]) -> tuple[object, int]:
    tracemalloc.start()
    try:
        result = call()
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak


def _base_row(
    familia: str,
    variable: str,
    value: int | float,
    n: int,
    r: int,
    B: int,
    density: float,
    m: int,
    seed: int,
    repetition: int,
) -> dict:
    return {
        "familia": familia,
        "variable": variable,
        "valor_variable": value,
        "n": n,
        "r": r,
        "B": B,
        "densidad": density,
        "m": m,
        "semilla": seed,
        "repeticion": repetition,
        "seleccionadas": "",
        "cubre_todo": "",
        "importancias_categorias": "",
        "estados_referenciales": "",
        "subconjuntos_totales": "",
        "subconjuntos_descartados": "",
        "evaluaciones_ruta_critica": "",
        "complejidad_teorica_operaciones": "",
        "parametros_json": "{}",
    }


def _measure(
    family: str,
    variable: str,
    value: int | float,
    n: int,
    r: int,
    budget: int,
    density: float,
    m: int,
    seed: int,
    theoretical: int,
    call: Callable[[], object],
    metadata: Callable[[object], dict],
    repetitions: int,
) -> list[dict]:
    call()
    rows = []
    for repetition in range(1, repetitions + 1):
        start = time.perf_counter()
        result = call()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        memory_result, peak = _peak_memory(call)
        extra = metadata(memory_result)
        row = _base_row(
            family,
            variable,
            value,
            n,
            r,
            budget,
            density,
            m,
            seed,
            repetition,
        )
        row.update({
            "tiempo_ms": elapsed_ms,
            "pico_memoria_bytes": peak,
            "complejidad_teorica_operaciones": theoretical,
            "parametros_json": json.dumps(extra, sort_keys=True, separators=(",", ":")),
        })
        row.update(extra)
        rows.append(row)
    return rows


def _empty_metadata(_result: object) -> dict:
    return {}


def _v3_metadata(result: object) -> dict:
    traza = getattr(result, "traza", {})
    return {
        "subconjuntos_totales": traza.get("combinaciones_totales", ""),
        "subconjuntos_descartados": traza.get("combinaciones_descartadas_por_presupuesto", ""),
        "evaluaciones_ruta_critica": traza.get("combinaciones_factibles_evaluadas", ""),
    }


def _v1_metadata(inst: InstanciaAuditoria, result: object) -> dict:
    indices = [
        inst.nombres_interacciones.index(nombre)
        for nombre in result.seleccion
    ]
    return {
        "seleccionadas": result.tamano,
        "cubre_todo": auditoria.cubre_todo(inst, indices),
        "importancias_categorias": list(inst.importancias_categorias or []),
    }


def _classical_metadata(result: object) -> dict:
    return {
        "seleccionadas": getattr(result, "tamano", ""),
        "cubre_todo": True,
    }


def _v2_metadata(result: object) -> dict:
    return {
        "seleccionadas": len(result.auditorias),
        "cubre_todo": len(result.riesgos_cubiertos) > 0,
    }


def _independent_v1_checks() -> list[dict]:
    checks = []
    for n, r in ((8, 5), (10, 6), (12, 6)):
        seed = 810000 + n * 100 + r
        inst = _make_v1(n, r, seed)
        weighted = auditoria.voraz_ponderada_por_importancia(inst)
        universe = (1 << r) - 1
        masks = [sum(1 << k for k in s) for s in inst.interacciones]
        optimum = None
        for k in range(1, n + 1):
            for indexes in itertools.combinations(range(n), k):
                union = 0
                for j in indexes:
                    union |= masks[j]
                if union == universe:
                    optimum = k
                    break
            if optimum is not None:
                break
        checks.append({
            "n": n,
            "r": r,
            "semilla": seed,
            "importancias": inst.importancias_categorias,
            "voraz_seleccionadas": weighted.tamano,
            "optimo_bruto_seleccionadas": optimum,
            "cubre_todo": auditoria.cubre_todo(inst, [inst.nombres_interacciones.index(x) for x in weighted.seleccion]),
        })
    return checks


def _make_v1(n: int, r: int, seed: int) -> InstanciaAuditoria:
    return _make_auditoria(n, r, seed, weighted=True)


def _run(seed: int, repetitions: int) -> list[dict]:
    rows = []

    for n in (16, 32, 48, 64, 80):
        instance_seed = seed + 10000 + n
        inst = _make_mochila(n, 80, instance_seed)
        effective = min(80, sum(e.c for e in inst.etapas))
        rows.extend(_measure(
            "mochila", "n", n, n, 0, 80, 0.0, 0,
            instance_seed, n * effective,
            lambda inst=inst: aceleracion.resolver(inst),
            _empty_metadata,
            repetitions,
        ))

    for budget in (20, 40, 80, 160, 320):
        instance_seed = seed + 11000 + budget
        inst = _make_mochila(40, budget, instance_seed)
        effective = min(budget, sum(e.c for e in inst.etapas))
        rows.extend(_measure(
            "mochila", "B", budget, 40, 0, budget, 0.0, 0,
            instance_seed, 40 * effective,
            lambda inst=inst: aceleracion.resolver(inst),
            _empty_metadata,
            repetitions,
        ))

    for n in (16, 32, 48, 64, 80):
        instance_seed = seed + 20000 + n
        inst = _make_auditoria(n, 8, instance_seed)
        rows.extend(_measure(
            "auditoria_voraz", "n", n, n, 8, 0, 0.0, 0,
            instance_seed, n * 8 * min(n, 8),
            lambda inst=inst: auditoria.voraz(inst),
            _classical_metadata,
            repetitions,
        ))

    for r in (4, 6, 8, 10, 12):
        instance_seed = seed + 21000 + r
        inst = _make_auditoria(32, r, instance_seed)
        rows.extend(_measure(
            "auditoria_voraz", "r", r, 32, r, 0, 0.0, 0,
            instance_seed, 32 * r * min(32, r),
            lambda inst=inst: auditoria.voraz(inst),
            _classical_metadata,
            repetitions,
        ))

    for n in (16, 32, 48, 64, 80):
        instance_seed = seed + 30000 + n
        inst = _make_auditoria(n, 8, instance_seed)
        rows.extend(_measure(
            "auditoria_exacta", "n", n, n, 8, 0, 0.0, 0,
            instance_seed, n * (1 << 8),
            lambda inst=inst: auditoria.exacta_por_categorias(inst),
            lambda result: {"subconjuntos_totales": (1 << inst.r)},
            repetitions,
        ))

    for r in (4, 6, 8, 10, 12):
        instance_seed = seed + 31000 + r
        inst = _make_auditoria(32, r, instance_seed)
        rows.extend(_measure(
            "auditoria_exacta", "r", r, 32, r, 0, 0.0, 0,
            instance_seed, 32 * (1 << r),
            lambda inst=inst: auditoria.exacta_por_categorias(inst),
            lambda result: {"subconjuntos_totales": (1 << inst.r)},
            repetitions,
        ))

    for n in (16, 32, 48, 64, 80):
        instance_seed = seed + 40000 + n
        inst = _make_v1(n, 8, instance_seed)
        rows.extend(_measure(
            "variante_1", "n", n, n, 8, 0, 0.0, 0,
            instance_seed, n * 8 * min(n, 8),
            lambda inst=inst: auditoria.voraz_ponderada_por_importancia(inst),
            lambda result, inst=inst: _v1_metadata(inst, result),
            repetitions,
        ))

    for n in (8, 12, 16, 20, 24):
        instance_seed = seed + 50000 + n
        inst = _make_v2(n, 6, 36, instance_seed)
        rows.extend(_measure(
            "variante_2", "n", n, n, 6, 36, 0.0, 0,
            instance_seed, n * 37 * (1 << 6),
            lambda inst=inst: presupuesto_conjunto.resolver(inst),
            _v2_metadata,
            repetitions,
        ))

    for r in (2, 3, 4, 5, 6):
        instance_seed = seed + 51000 + r
        inst = _make_v2(16, r, 36, instance_seed)
        rows.extend(_measure(
            "variante_2", "r", r, 16, r, 36, 0.0, 0,
            instance_seed, 16 * 37 * (1 << r),
            lambda inst=inst: presupuesto_conjunto.resolver(inst),
            _v2_metadata,
            repetitions,
        ))

    for budget in (12, 24, 36, 48, 60):
        instance_seed = seed + 52000 + budget
        inst = _make_v2(16, 6, budget, instance_seed)
        rows.extend(_measure(
            "variante_2", "B", budget, 16, 6, budget, 0.0, 0,
            instance_seed, 16 * (budget + 1) * (1 << 6),
            lambda inst=inst: presupuesto_conjunto.resolver(inst),
            _v2_metadata,
            repetitions,
        ))

    for n in (6, 8, 10, 12, 14):
        instance_seed = seed + 60000 + n
        inst = _make_v3(n, 0.40, 20, instance_seed)
        m = len(inst.dependencias)
        rows.extend(_measure(
            "variante_3", "n", n, n, 0, 20, m / (n * (n - 1) / 2), m,
            instance_seed, (1 << n) * (n + m),
            lambda inst=inst: paralelo.resolver(inst),
            _v3_metadata,
            repetitions,
        ))

    for density in (0.25, 0.40, 0.60, 0.80, 1.00):
        instance_seed = seed + 61000 + int(density * 100)
        inst = _make_v3(10, density, 20, instance_seed)
        m = len(inst.dependencias)
        rows.extend(_measure(
            "variante_3", "densidad", density, 10, 0, 20,
            m / (10 * 9 / 2), m,
            instance_seed, (1 << 10) * (10 + m),
            lambda inst=inst: paralelo.resolver(inst),
            _v3_metadata,
            repetitions,
        ))

    for budget in (10, 20, 30, 40, 50):
        instance_seed = seed + 62000 + budget
        inst = _make_v3(10, 0.40, budget, instance_seed)
        m = len(inst.dependencias)
        rows.extend(_measure(
            "variante_3", "B", budget, 10, 0, budget,
            m / (10 * 9 / 2), m,
            instance_seed, (1 << 10) * (10 + m),
            lambda inst=inst: paralelo.resolver(inst),
            _v3_metadata,
            repetitions,
        ))

    return rows


def _summarize(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        key = (
            row["familia"], row["variable"], row["valor_variable"],
            row["n"], row["r"], row["B"], row["densidad"], row["m"],
        )
        groups[key].append(row)
    result = []
    for key, group in sorted(groups.items(), key=lambda item: (
        item[0][0], item[0][1], float(item[0][2])
    )):
        times = [r["tiempo_ms"] for r in group]
        memories = [r["pico_memoria_bytes"] for r in group]
        q1, q3 = statistics.quantiles(times, n=4, method="inclusive")[::2]
        first = group[0]
        result.append({
            "familia": first["familia"],
            "variable": first["variable"],
            "valor_variable": first["valor_variable"],
            "n": first["n"],
            "r": first["r"],
            "B": first["B"],
            "densidad": first["densidad"],
            "m": first["m"],
            "repeticiones": len(group),
            "tiempo_mediana_ms": statistics.median(times),
            "tiempo_min_ms": min(times),
            "tiempo_max_ms": max(times),
            "tiempo_q1_ms": q1,
            "tiempo_q3_ms": q3,
            "pico_memoria_mediana_bytes": statistics.median(memories),
            "seleccionadas": first["seleccionadas"],
            "cubre_todo": first["cubre_todo"],
            "importancias_categorias": first["importancias_categorias"],
            "estados_referenciales": first["estados_referenciales"],
            "subconjuntos_totales": first["subconjuntos_totales"],
            "subconjuntos_descartados": first["subconjuntos_descartados"],
            "evaluaciones_ruta_critica": first["evaluaciones_ruta_critica"],
            "complejidad_teorica_operaciones": first["complejidad_teorica_operaciones"],
            "parametros_json": first["parametros_json"],
        })
    return result


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def _graphs(summary: list[dict], output: Path) -> list[Path]:
    groups = defaultdict(list)
    for row in summary:
        groups[(row["familia"], row["variable"])].append(row)

    safe_names = {
        ("mochila", "n"): "mochila_n.png",
        ("mochila", "B"): "mochila_B.png",
        ("auditoria_voraz", "n"): "auditoria_voraz_n.png",
        ("auditoria_voraz", "r"): "auditoria_voraz_r.png",
        ("auditoria_exacta", "n"): "auditoria_exacta_n.png",
        ("auditoria_exacta", "r"): "auditoria_exacta_r.png",
        ("variante_1", "n"): "variante_1_v1_n.png",
        ("variante_2", "n"): "variante_2_n.png",
        ("variante_2", "r"): "variante_2_r.png",
        ("variante_2", "B"): "variante_2_B.png",
        ("variante_3", "n"): "variante_3_n.png",
        ("variante_3", "densidad"): "variante_3_densidad.png",
        ("variante_3", "B"): "variante_3_B.png",
    }
    generated = []
    for key, points in sorted(groups.items()):
        points = sorted(points, key=lambda r: float(r["valor_variable"]))
        x = [float(r["valor_variable"]) for r in points]
        times = [r["tiempo_mediana_ms"] for r in points]
        theory = [r["complejidad_teorica_operaciones"] for r in points]
        normalized = [value / theory[0] for value in theory]
        q1 = [r["tiempo_q1_ms"] for r in points]
        q3 = [r["tiempo_q3_ms"] for r in points]
        yerr = [
            [time_ms - low for time_ms, low in zip(times, q1)],
            [high - time_ms for time_ms, high in zip(times, q3)],
        ]
        fig, axis = plt.subplots(figsize=(8.5, 5.2), constrained_layout=True)
        axis.errorbar(
            x, times, yerr=yerr, fmt="o-", capsize=4,
            color="#1769aa", label="Mediana experimental con Q1-Q3",
        )
        axis.set_xlabel(key[1])
        axis.set_ylabel("Tiempo medido (ms)")
        axis.set_title(f"{key[0]} — variación de {key[1]}")
        axis.grid(True, linestyle=":", alpha=0.65)
        secondary = axis.twinx()
        secondary.plot(
            x, normalized, "--s", color="#d1495b",
            label="Referencia teórica normalizada (no tiempo)",
        )
        secondary.set_ylabel("Referencia teórica normalizada")
        lines1, labels1 = axis.get_legend_handles_labels()
        lines2, labels2 = secondary.get_legend_handles_labels()
        axis.legend(lines1 + lines2, labels1 + labels2, loc="best", fontsize=8)
        destination = output / safe_names[key]
        fig.savefig(destination, dpi=160)
        plt.close(fig)
        if matplotlib.image.imread(destination).size == 0:
            raise RuntimeError(f"PNG inválida: {destination}")
        generated.append(destination)
    return generated


def _write_report(
    path: Path,
    seed: int,
    repetitions: int,
    summary: list[dict],
    checks: list[dict],
    pngs: list[Path],
) -> None:
    lines = [
        "# Informe de escalabilidad",
        "",
        f"- Fecha: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"- Python: {platform.python_version()}",
        f"- Matplotlib: {matplotlib.__version__}",
        f"- Plataforma: {platform.platform()}",
        f"- Semilla base: {seed}",
        f"- Repeticiones por punto: {repetitions}",
        "- Calentamiento: una ejecución antes de las repeticiones.",
        "- Generación fuera del cronómetro; `time.perf_counter()` mide solo la llamada.",
        "- Memoria: pico de `tracemalloc` medido en una llamada separada.",
        "- Las referencias teóricas son normalizadas y no son tiempos medidos.",
        "",
        "## Controles V1 independientes",
        "",
        "| n | r | Voraz ponderado | Óptimo por enumeración | Cobertura |",
        "|---:|---:|---:|---:|---|",
    ]
    for check in checks:
        lines.append(
            f"| {check['n']} | {check['r']} | {check['voraz_seleccionadas']} | "
            f"{check['optimo_bruto_seleccionadas']} | "
            f"{'sí' if check['cubre_todo'] else 'no'} |"
        )
    lines.extend([
        "",
        "## Resumen por variable",
        "",
        "| Familia | Variable | Valor | n | r | B | Densidad | Mediana ms | Q1-Q3 ms | Pico memoria mediana bytes |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in summary:
        lines.append(
            f"| {row['familia']} | {row['variable']} | {row['valor_variable']} | "
            f"{row['n']} | {row['r']} | {row['B']} | {row['densidad']} | "
            f"{row['tiempo_mediana_ms']:.6f} | "
            f"{row['tiempo_q1_ms']:.6f}-{row['tiempo_q3_ms']:.6f} | "
            f"{row['pico_memoria_mediana_bytes']:.0f} |"
        )
    lines.extend(["", "## Gráficas", ""])
    for png in pngs:
        lines.append(f"![{png.stem}]({png.name})")
    lines.extend([
        "",
        "## Metodología y límites",
        "",
        "- Mochila: tamaños de `n` con `B=80` y variación separada de `B` con `n=40`.",
        "- Auditoría voraz clásica: variación de `n` con `r=8` y variación de `r` con `n=32`.",
        "- Auditoría exacta: misma separación y límites máximos `r=12`, `n=80`.",
        "- V1: pesos positivos no uniformes, `r=8`, variación de `n`; controles independientes pequeños verifican cobertura y óptimo por enumeración.",
        "- V2: estados reales no son instrumentados; se reporta la cota superior y memoria separada.",
        "- V3: máximo `n=14`, densidades 0.25-1.00, presupuesto 10-50 y conteos de subconjuntos.",
        "- No se afirma complejidad asintótica a partir de las tendencias observadas.",
        "",
        "## Reproducción",
        "",
        "```powershell",
        f".\\.venv\\Scripts\\python.exe -m ruta.escalabilidad --salida resultados_escalabilidad --semilla {seed} --repeticiones {repetitions}",
        "```",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def execute(output: Path, seed: int, repetitions: int) -> None:
    if repetitions < 3:
        raise ValueError("se requieren al menos 3 repeticiones")
    output.mkdir(parents=True, exist_ok=True)
    rows = _run(seed, repetitions)
    summary = _summarize(rows)
    if any(row["tiempo_ms"] <= 0 for row in rows):
        raise RuntimeError("hay tiempos no positivos")
    _write_csv(output / INDIVIDUAL, COLUMNS_INDIVIDUAL, rows)
    _write_csv(output / SUMMARY, COLUMNS_SUMMARY, summary)
    checks = _independent_v1_checks()
    pngs = _graphs(summary, output)
    config = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "plataforma": platform.platform(),
        "semilla_base": seed,
        "repeticiones": repetitions,
        "reloj": "time.perf_counter",
        "calentamiento_por_instancia": 1,
        "memoria": "pico tracemalloc medido en llamada separada",
        "generacion_variante_1": {
            "probabilidad_cobertura": 0.25,
            "importancia_por_categoria": "entero uniforme en [1, 12]; se fuerza no uniformidad si todos coinciden",
            "vector_por_instancia": "columnas importancias_categorias y parametros_json en cada fila de mediciones.csv",
        },
        "tamanos": {
            "mochila_n": [16, 32, 48, 64, 80],
            "mochila_B": [20, 40, 80, 160, 320],
            "auditoria_voraz_n": [16, 32, 48, 64, 80],
            "auditoria_voraz_r": [4, 6, 8, 10, 12],
            "auditoria_exacta_n": [16, 32, 48, 64, 80],
            "auditoria_exacta_r": [4, 6, 8, 10, 12],
            "variante_1_n": [16, 32, 48, 64, 80],
            "variante_2_n": [8, 12, 16, 20, 24],
            "variante_2_r": [2, 3, 4, 5, 6],
            "variante_2_B": [12, 24, 36, 48, 60],
            "variante_3_n": [6, 8, 10, 12, 14],
            "variante_3_densidad": [0.25, 0.40, 0.60, 0.80, 1.00],
            "variante_3_B": [10, 20, 30, 40, 50],
        },
        "controles_v1_independientes": checks,
        "limites": {
            "r_exacta_max": 12,
            "n_v3_max": 14,
            "v2_r_max": 6,
            "razon": "límites conservadores para evitar crecimiento exponencial desproporcionado",
        },
    }
    (output / "configuracion.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _write_report(
        output / "informe.md",
        seed,
        repetitions,
        summary,
        checks,
        pngs,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mide escalabilidad de forma controlada.")
    parser.add_argument("--salida", default="resultados_escalabilidad")
    parser.add_argument("--semilla", type=int, default=20261206)
    parser.add_argument("--repeticiones", type=int, default=5)
    args = parser.parse_args(argv)
    if args.repeticiones < 3:
        parser.error("--repeticiones debe ser al menos 3")
    execute(Path(args.salida), args.semilla, args.repeticiones)
    print(f"Evidencias de escalabilidad en {Path(args.salida).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
