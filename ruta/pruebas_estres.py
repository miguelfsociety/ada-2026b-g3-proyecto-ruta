"""Pruebas de estrés acotadas para los algoritmos existentes del proyecto.

Las instancias se generan antes de cronometrar. Cada punto se ejecuta en un
proceso aislado con timeout; la memoria se mide en una llamada separada con
tracemalloc. Ningún algoritmo del proyecto se modifica ni instrumenta.
"""

from __future__ import annotations

import argparse
import csv
import json
import multiprocessing
import platform
import random
import statistics
import time
import traceback
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.image
import matplotlib.pyplot as plt
import tracemalloc

from . import aceleracion, auditoria, paralelo, presupuesto_conjunto
from .modelos import (
    Etapa,
    InstanciaAceleracion,
    InstanciaAuditoria,
    InstanciaParalelo,
    InstanciaPresupuestoConjunto,
)


_MEASURE_COLUMNS = [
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
    "estado",
    "tiempo_ms",
    "memoria_pico_bytes",
    "resultado",
    "seleccionadas",
    "cubre_todo",
    "presupuesto_utilizado",
    "importancias_categorias",
    "estados_alcanzados",
    "cota_estados",
    "subconjuntos_totales",
    "subconjuntos_descartados",
    "evaluaciones_ruta_critica",
    "operaciones_teoricas",
    "tiempo_generacion_ms",
    "verificacion",
    "detalle",
    "parametros_json",
]

_SUMMARY_COLUMNS = [
    "familia",
    "variable",
    "valor_variable",
    "n",
    "r",
    "B",
    "densidad",
    "m",
    "repeticiones_completadas",
    "estado",
    "tiempo_mediana_ms",
    "tiempo_min_ms",
    "tiempo_max_ms",
    "tiempo_q1_ms",
    "tiempo_q3_ms",
    "memoria_pico_mediana_bytes",
    "memoria_pico_max_bytes",
    "resultado",
    "seleccionadas",
    "cubre_todo",
    "presupuesto_utilizado",
    "importancias_categorias",
    "estados_alcanzados",
    "cota_estados",
    "subconjuntos_totales",
    "subconjuntos_descartados",
    "evaluaciones_ruta_critica",
    "operaciones_teoricas",
    "tiempo_generacion_ms",
    "verificacion",
    "detalle",
    "parametros_json",
]


def _crear_mochila(n: int, budget: int, seed: int) -> InstanciaAceleracion:
    rng = random.Random(seed)
    etapas = []
    for i in range(n):
        duration = rng.randint(8, 40)
        etapas.append(
            Etapa(duration, rng.randint(1, 16), rng.randint(0, duration), f"E{i + 1:05}")
        )
    return InstanciaAceleracion(etapas, budget)


def _crear_auditoria(
    n: int, r: int, density: float, seed: int, weighted: bool = False
) -> InstanciaAuditoria:
    if n < r:
        raise ValueError("el generador de auditoría requiere n >= r")
    rng = random.Random(seed)
    sets = [set() for _ in range(n)]
    for k in range(r):
        for j in range(n):
            if rng.random() < density:
                sets[j].add(k)
        if not any(k in subset for subset in sets):
            sets[rng.randrange(n)].add(k)
    importances = [rng.randint(1, 100) for _ in range(r)] if weighted else [1] * r
    if weighted and len(set(importances)) == 1:
        importances[-1] += 1
    return InstanciaAuditoria(
        categorias=[f"R{k + 1:04}" for k in range(r)],
        interacciones=[frozenset(subset) for subset in sets],
        nombres_interacciones=[f"I{j + 1:05}" for j in range(n)],
        importancias_categorias=importances,
    )


def _crear_v2(n: int, r: int, budget: int, seed: int) -> InstanciaPresupuestoConjunto:
    rng = random.Random(seed)
    sets = [set() for _ in range(n)]
    for k in range(r):
        for j in range(n):
            if rng.random() < 0.35:
                sets[j].add(k)
        if not any(k in subset for subset in sets):
            sets[rng.randrange(n)].add(k)
    stages = []
    audit_costs = []
    for j in range(n):
        duration = rng.randint(8, 35)
        stages.append(
            Etapa(duration, rng.randint(1, 6), rng.randint(0, duration), f"E{j + 1:05}")
        )
        audit_costs.append(rng.randint(1, 4))
    audit_inst = InstanciaAuditoria(
        categorias=[f"R{k + 1:04}" for k in range(r)],
        interacciones=[frozenset(subset) for subset in sets],
        nombres_interacciones=[stage.nombre for stage in stages],
        costos_interacciones=audit_costs,
    )
    return InstanciaPresupuestoConjunto(stages, audit_inst, budget)


def _crear_v3(n: int, density: float, budget: int, seed: int) -> InstanciaParalelo:
    rng = random.Random(seed)
    stages = []
    for i in range(n):
        duration = rng.randint(6, 25)
        stages.append(
            Etapa(duration, rng.randint(1, 8), rng.randint(0, duration), f"E{i + 1:05}")
        )
    chain = [(f"E{i:05}", f"E{i + 1:05}") for i in range(1, n)]
    candidates = [
        (f"E{i:05}", f"E{j:05}")
        for i in range(1, n + 1)
        for j in range(i + 2, n + 1)
    ]
    max_edges = n * (n - 1) // 2
    target_edges = min(max_edges, max(n - 1, round(density * max_edges)))
    additional = max(0, target_edges - len(chain))
    return InstanciaParalelo(
        stages,
        chain + rng.sample(candidates, min(additional, len(candidates))),
        budget,
    )


def _build(spec: dict[str, Any]) -> object:
    family = spec["familia"]
    args = spec["generador"]
    if family == "aceleracion":
        return _crear_mochila(args["n"], args["B"], args["semilla"])
    if family in ("auditoria_voraz", "auditoria_exacta", "variante_1"):
        return _crear_auditoria(
            args["n"], args["r"], args["densidad"], args["semilla"],
            weighted=family == "variante_1",
        )
    if family == "variante_2":
        return _crear_v2(args["n"], args["r"], args["B"], args["semilla"])
    if family == "variante_3":
        return _crear_v3(args["n"], args["densidad"], args["B"], args["semilla"])
    raise ValueError(f"familia de estrés desconocida: {family}")


def _algorithm(family: str, inst: object) -> object:
    if family == "aceleracion":
        return aceleracion.resolver(inst)
    if family == "auditoria_voraz":
        return auditoria.voraz(inst)
    if family == "auditoria_exacta":
        return auditoria.exacta_por_categorias(inst)
    if family == "variante_1":
        return auditoria.voraz_ponderada_por_importancia(inst)
    if family == "variante_2":
        return presupuesto_conjunto.resolver(inst)
    if family == "variante_3":
        return paralelo.resolver(inst)
    raise ValueError(f"familia de estrés desconocida: {family}")


def _validate(family: str, inst: object, result: object) -> dict:
    if family == "aceleracion":
        if result.costo > inst.presupuesto:
            raise RuntimeError("mochila excedió el presupuesto")
        if result.reduccion > sum(stage.d for stage in inst.etapas):
            raise RuntimeError("mochila reportó una reducción superior a la disponible")
        return {
            "resultado": result.duracion_minima,
            "presupuesto_utilizado": result.costo,
            "seleccionadas": len(result.etapas_aceleradas),
            "verificacion": "costo y reducción válidos",
        }

    if family in ("auditoria_voraz", "auditoria_exacta", "variante_1"):
        if family == "auditoria_exacta":
            if result is None:
                raise RuntimeError("la auditoría exacta devolvió None para r permitido")
            indexes = result
            selected = len(result)
        else:
            selected = result.seleccion
            indexes = [
                inst.nombres_interacciones.index(name)
                for name in selected
            ]
            selected = result.tamano
        covered = auditoria.cubre_todo(inst, indexes)
        if not covered:
            raise RuntimeError("la selección de auditoría no cubre todas las categorías")
        details = {
            "resultado": selected,
            "seleccionadas": selected,
            "cubre_todo": True,
            "verificacion": "cobertura completa",
        }
        if family == "variante_1":
            details["importancias_categorias"] = list(inst.importancias_categorias or [])
        return details

    if family == "variante_2":
        covered = set(result.riesgos_cubiertos) == set(inst.auditoria.categorias)
        within_budget = result.presupuesto_utilizado <= inst.presupuesto
        if not covered or not within_budget:
            raise RuntimeError("V2 no respetó la cobertura o el presupuesto")
        return {
            "resultado": result.reduccion_total,
            "seleccionadas": len(result.auditorias),
            "cubre_todo": True,
            "presupuesto_utilizado": result.presupuesto_utilizado,
            "verificacion": "cobertura completa y presupuesto respetado",
        }

    if family == "variante_3":
        accelerated = set(result.etapas_aceleradas)
        cost = sum(stage.c for stage in inst.etapas if stage.nombre in accelerated)
        route_duration, _ = paralelo.calcular_ruta_critica(inst, accelerated)
        checks = result.traza.get("verificacion", {})
        if cost > inst.presupuesto or route_duration != result.duracion_optimizada:
            raise RuntimeError("V3 no respetó presupuesto o ruta crítica")
        if not checks or not all(checks.values()):
            raise RuntimeError("la verificación interna de V3 no fue satisfactoria")
        return {
            "resultado": result.duracion_optimizada,
            "presupuesto_utilizado": cost,
            "seleccionadas": len(accelerated),
            "subconjuntos_totales": result.traza["combinaciones_totales"],
            "subconjuntos_descartados": (
                result.traza["combinaciones_descartadas_por_presupuesto"]
            ),
            "evaluaciones_ruta_critica": (
                result.traza["combinaciones_factibles_evaluadas"]
            ),
            "verificacion": "presupuesto y ruta crítica recomputados",
        }

    raise ValueError(f"familia de estrés desconocida: {family}")


def _worker(connection: Any, family: str, inst: object, repetitions: int) -> None:
    try:
        _algorithm(family, inst)
        connection.send({"tipo": "calentamiento"})
        for repetition in range(1, repetitions + 1):
            started = time.perf_counter()
            result = _algorithm(family, inst)
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            metadata = _validate(family, inst, result)

            tracemalloc.start()
            try:
                _algorithm(family, inst)
                _current, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            connection.send({
                "tipo": "medicion",
                "repeticion": repetition,
                "tiempo_ms": elapsed_ms,
                "memoria_pico_bytes": peak,
                "metadata": metadata,
            })
        connection.send({"tipo": "terminado"})
    except Exception as error:
        connection.send({
            "tipo": "error",
            "error": f"{type(error).__name__}: {error}",
            "traceback": traceback.format_exc(),
        })
    finally:
        connection.close()


def _max_edges(n: int, density: float) -> int:
    return min(n * (n - 1) // 2, max(n - 1, round(density * n * (n - 1) / 2)))


def _spec(
    family: str,
    variable: str,
    value: int | float,
    n: int,
    r: int,
    budget: int,
    density: float,
    seed: int,
    generator_args: dict,
) -> dict:
    return {
        "familia": family,
        "variable": variable,
        "valor_variable": value,
        "n": n,
        "r": r,
        "B": budget,
        "densidad": density,
        "semilla": seed,
        "generador": generator_args,
    }


def _make_specs(seed: int) -> list[dict]:
    specs = []

    def add(family: str, variable: str, value: int | float, n: int, r: int,
            budget: int, density: float, offset: int, args: dict) -> None:
        point_seed = seed + offset + int(round(float(value) * 1000))
        gen = dict(args, semilla=point_seed)
        specs.append(_spec(
            family, variable, value, n, r, budget, density, point_seed, gen
        ))

    for n in (250, 500, 1000, 1500, 2000):
        add("aceleracion", "n", n, n, 0, 800, 0.0, 10000, {"n": n, "B": 800})
    for budget in (100, 250, 500, 1000, 1600):
        add("aceleracion", "B", budget, 1000, 0, budget, 0.0, 11000,
            {"n": 1000, "B": budget})

    for n in (500, 1000, 2000, 5000, 10000):
        add("auditoria_voraz", "n", n, n, 80, 0, 0.08, 20000,
            {"n": n, "r": 80, "densidad": 0.08})
    for r in (8, 16, 32, 64, 120):
        add("auditoria_voraz", "r", r, 5000, r, 0, 0.08, 21000,
            {"n": 5000, "r": r, "densidad": 0.08})
    for density in (0.01, 0.03, 0.08, 0.15, 0.25):
        add("auditoria_voraz", "densidad", density, 5000, 80, 0, density, 22000,
            {"n": 5000, "r": 80, "densidad": density})

    for n in (500, 1000, 2000, 5000, 10000):
        add("variante_1", "n", n, n, 80, 0, 0.08, 30000,
            {"n": n, "r": 80, "densidad": 0.08})

    for n in (250, 500, 1000, 2000, 4000):
        add("auditoria_exacta", "n", n, n, 8, 0, 0.08, 40000,
            {"n": n, "r": 8, "densidad": 0.08})
    for r in (4, 6, 8, 10, 12, 14):
        add("auditoria_exacta", "r", r, 80, r, 0, 0.08, 41000,
            {"n": 80, "r": r, "densidad": 0.08})

    for n in (4, 6, 8, 10, 12):
        add("variante_2", "n", n, n, 4, 25, 0.35, 50000,
            {"n": n, "r": 4, "B": 25})
    for r in (2, 3, 4, 5, 6):
        add("variante_2", "r", r, 8, r, 25, 0.35, 51000,
            {"n": 8, "r": r, "B": 25})
    for budget in (8, 16, 24, 32, 40):
        add("variante_2", "B", budget, 8, 4, budget, 0.35, 52000,
            {"n": 8, "r": 4, "B": budget})

    for n in (6, 8, 10, 12, 14, 16):
        add("variante_3", "n", n, n, 0, 20, 0.40, 60000,
            {"n": n, "densidad": 0.40, "B": 20})
    for density in (0.25, 0.40, 0.60, 0.80, 1.00):
        add("variante_3", "densidad", density, 12, 0, 20, density, 61000,
            {"n": 12, "densidad": density, "B": 20})
    for budget in (10, 20, 30, 40, 50):
        add("variante_3", "B", budget, 12, 0, budget, 0.40, 62000,
            {"n": 12, "densidad": 0.40, "B": budget})
    return specs


def _operation_estimate(spec: dict, inst: object | None = None) -> int:
    family, n, r, budget = spec["familia"], spec["n"], spec["r"], spec["B"]
    if family == "aceleracion":
        effective = min(budget, sum(stage.c for stage in inst.etapas)) if inst else budget
        return n * (effective + 1)
    if family in ("auditoria_voraz", "variante_1"):
        return n * r * min(n, r)
    if family == "auditoria_exacta":
        return n * (1 << r)
    if family == "variante_2":
        return n * (budget + 1) * (1 << r)
    if family == "variante_3":
        edges = len(inst.dependencias) if inst else _max_edges(n, spec["densidad"])
        return (1 << n) * (n + edges)
    raise ValueError(f"familia desconocida: {family}")


def _base_row(spec: dict, generation_ms: float, operations: int) -> dict:
    return {
        "familia": spec["familia"],
        "variable": spec["variable"],
        "valor_variable": spec["valor_variable"],
        "n": spec["n"],
        "r": spec["r"],
        "B": spec["B"],
        "densidad": spec["densidad"],
        "m": "",
        "semilla": spec["semilla"],
        "repeticion": "",
        "estado": "",
        "tiempo_ms": "",
        "memoria_pico_bytes": "",
        "resultado": "",
        "seleccionadas": "",
        "cubre_todo": "",
        "presupuesto_utilizado": "",
        "importancias_categorias": "",
        "estados_alcanzados": "",
        "cota_estados": "",
        "subconjuntos_totales": "",
        "subconjuntos_descartados": "",
        "evaluaciones_ruta_critica": "",
        "operaciones_teoricas": operations,
        "tiempo_generacion_ms": generation_ms,
        "verificacion": "",
        "detalle": "",
        "parametros_json": json.dumps(spec, sort_keys=True, separators=(",", ":")),
    }


def _preflight_reason(spec: dict, args: argparse.Namespace) -> str | None:
    n, r, budget, family = spec["n"], spec["r"], spec["B"], spec["familia"]
    if family == "aceleracion" and n * (budget + 1) > args.max_dp_cells:
        return f"cota n*(B+1) excede --max-dp-cells={args.max_dp_cells}"
    if family in ("auditoria_voraz", "variante_1"):
        estimate = n * r * min(n, r)
        if estimate > args.max_greedy_ops:
            return f"cota de trabajo {estimate} excede --max-greedy-ops={args.max_greedy_ops}"
    if family == "auditoria_exacta":
        estimate = n * (1 << r)
        if estimate > args.max_exact_ops:
            return f"n*2^r={estimate} excede --max-exact-ops={args.max_exact_ops}"
    if family == "variante_2":
        estimate = n * (budget + 1) * (1 << r)
        if estimate > args.max_v2_states:
            return f"cota n*(B+1)*2^r={estimate} excede --max-v2-states={args.max_v2_states}"
    if family == "variante_3":
        if n > args.max_v3_n:
            return f"n={n} excede --max-v3-n={args.max_v3_n}"
        estimate = _operation_estimate(spec)
        if estimate > args.max_v3_ops:
            return f"cota 2^n*(n+m)={estimate} excede --max-v3-ops={args.max_v3_ops}"
    return None


def _run_bounded(
    spec: dict,
    inst: object,
    generation_ms: float,
    operations: int,
    repetitions: int,
    timeout_seconds: float,
) -> list[dict]:
    ctx = multiprocessing.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(
        target=_worker,
        args=(sender, spec["familia"], inst, repetitions),
        daemon=True,
    )
    base = _base_row(spec, generation_ms, operations)
    process.start()
    sender.close()
    deadline = time.monotonic() + timeout_seconds
    rows = []
    finished = False
    failure = None
    try:
        while time.monotonic() < deadline:
            if receiver.poll(0.1):
                message = receiver.recv()
                if message["tipo"] == "medicion":
                    row = dict(base)
                    row.update({
                        "m": len(inst.dependencias) if spec["familia"] == "variante_3" else "",
                        "repeticion": message["repeticion"],
                        "estado": "OK",
                        "tiempo_ms": message["tiempo_ms"],
                        "memoria_pico_bytes": message["memoria_pico_bytes"],
                    })
                    row.update(message["metadata"])
                    row["parametros_json"] = json.dumps(
                        {
                            "experimento": spec,
                            "resultado": message["metadata"],
                        },
                        sort_keys=True,
                        separators=(",", ":"),
                    )
                    rows.append(row)
                elif message["tipo"] == "error":
                    failure = message
                    finished = True
                    break
                elif message["tipo"] == "terminado":
                    finished = True
                    break
            elif not process.is_alive():
                break

        if not finished and process.is_alive():
            process.terminate()
            process.join()
            row = dict(base)
            row.update({
                "estado": "TIMEOUT",
                "repeticion": len(rows) + 1,
                "detalle": f"punto excedió timeout de {timeout_seconds:g} s; proceso terminado",
            })
            rows.append(row)
        elif failure:
            row = dict(base)
            row.update({
                "estado": "ERROR",
                "repeticion": len(rows) + 1,
                "detalle": failure["error"] + "\n" + failure["traceback"],
            })
            rows.append(row)
        elif not finished and process.exitcode not in (0, None):
            row = dict(base)
            row.update({
                "estado": "ERROR",
                "repeticion": len(rows) + 1,
                "detalle": f"proceso terminó con código {process.exitcode} sin resultado",
            })
            rows.append(row)
    finally:
        if process.is_alive():
            process.terminate()
        process.join()
        receiver.close()
    return rows


def _execute_point(
    spec: dict, args: argparse.Namespace, repetitions: int
) -> list[dict]:
    reason = _preflight_reason(spec, args)
    if reason:
        row = _base_row(spec, 0.0, _operation_estimate(spec))
        row.update({"estado": "SKIPPED_LIMIT", "detalle": reason})
        return [row]

    started = time.perf_counter()
    inst = _build(spec)
    generation_ms = (time.perf_counter() - started) * 1000.0
    operations = _operation_estimate(spec, inst)
    rows = _run_bounded(
        spec, inst, generation_ms, operations, repetitions, args.timeout_seconds
    )
    if spec["familia"] == "variante_2":
        bound = spec["n"] * (spec["B"] + 1) * (1 << spec["r"])
        for row in rows:
            row["cota_estados"] = bound
            row["estados_alcanzados"] = ""
    if spec["familia"] == "variante_3":
        for row in rows:
            row["m"] = len(inst.dependencias)
    return rows


def _summarize(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        key = (
            row["familia"], row["variable"], row["valor_variable"],
            row["n"], row["r"], row["B"], row["densidad"], row["m"],
        )
        groups[key].append(row)
    summaries = []
    for _key, group in sorted(
        groups.items(),
        key=lambda item: (
            item[0][0], item[0][1], float(item[0][2])
        ),
    ):
        successful = [row for row in group if row["estado"] == "OK"]
        first = group[0]
        summary = {column: first.get(column, "") for column in _SUMMARY_COLUMNS}
        summary.update({
            "repeticiones_completadas": len(successful),
            "estado": (
                "OK" if len(successful) == len(group)
                else ("PARCIAL" if successful else first["estado"])
            ),
            "detalle": "; ".join(
                row["detalle"] for row in group if row.get("detalle")
            ),
        })
        if successful:
            times = [float(row["tiempo_ms"]) for row in successful]
            memory = [int(row["memoria_pico_bytes"]) for row in successful]
            if len(times) == 1:
                q1 = q3 = times[0]
            else:
                q1, q3 = statistics.quantiles(times, n=4, method="inclusive")[::2]
            for key, value in {
                "tiempo_mediana_ms": statistics.median(times),
                "tiempo_min_ms": min(times),
                "tiempo_max_ms": max(times),
                "tiempo_q1_ms": q1,
                "tiempo_q3_ms": q3,
                "memoria_pico_mediana_bytes": statistics.median(memory),
                "memoria_pico_max_bytes": max(memory),
            }.items():
                summary[key] = value
            for metadata_key in (
                "resultado", "seleccionadas", "cubre_todo",
                "presupuesto_utilizado", "estados_alcanzados", "cota_estados",
                "subconjuntos_totales", "subconjuntos_descartados",
                "evaluaciones_ruta_critica", "verificacion",
                "importancias_categorias",
            ):
                summary[metadata_key] = successful[-1].get(metadata_key, "")
        summaries.append(summary)
    return summaries


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def _graph_data(
    summary: list[dict], output: Path, requested_repetitions: int
) -> list[Path]:
    groups = defaultdict(list)
    for row in summary:
        if row["estado"] in ("OK", "PARCIAL") and row["tiempo_mediana_ms"] != "":
            groups[(row["familia"], row["variable"])].append(row)
    generated = []
    for (family, variable), points in sorted(groups.items()):
        points.sort(key=lambda row: float(row["valor_variable"]))
        complete = [row for row in points if row["estado"] == "OK"]
        partial = [row for row in points if row["estado"] == "PARCIAL"]
        prefix = f"{family}_{variable}"
        for metric, column, ylabel in (
            ("tiempo", "tiempo_mediana_ms", "Tiempo medido (ms)"),
            ("memoria", "memoria_pico_mediana_bytes", "Pico de memoria Python (bytes, tracemalloc)"),
        ):
            fig, axis = plt.subplots(figsize=(8, 5), constrained_layout=True)
            if complete:
                axis.plot(
                    [float(row["valor_variable"]) for row in complete],
                    [float(row[column]) for row in complete],
                    "o-",
                    color="#1769aa",
                    label="Punto completo",
                )
            if partial:
                axis.scatter(
                    [float(row["valor_variable"]) for row in partial],
                    [float(row[column]) for row in partial],
                    marker="X",
                    s=90,
                    color="#d1495b",
                    label="PARCIAL: timeout; mediana solo de reps completadas",
                    zorder=3,
                )
                for row in partial:
                    axis.annotate(
                        f"PARCIAL ({row['repeticiones_completadas']}/{requested_repetitions} reps)",
                        (float(row["valor_variable"]), float(row[column])),
                        xytext=(5, 6),
                        textcoords="offset points",
                        fontsize=7,
                    )
            axis.set_xlabel(variable)
            axis.set_ylabel(ylabel)
            axis.set_title(f"{family}: {metric} frente a {variable}")
            axis.grid(True, linestyle=":", alpha=0.65)
            if complete or partial:
                axis.legend(fontsize=8)
            destination = output / f"{prefix}_{metric}.png"
            fig.savefig(destination, dpi=150)
            plt.close(fig)
            image = matplotlib.image.imread(destination)
            if image.ndim < 2 or not image.shape[0] or not image.shape[1]:
                raise RuntimeError(f"PNG inválida: {destination}")
            generated.append(destination)
    return generated


def _write_report(
    path: Path,
    seed: int,
    repetitions: int,
    timeout: float,
    summary: list[dict],
    pngs: list[Path],
    limits: dict,
) -> None:
    completed = [
        row for row in summary if row["estado"] in ("OK", "PARCIAL")
        and row["tiempo_mediana_ms"] != ""
    ]
    timeouts = [
        row for row in summary
        if row["estado"] == "TIMEOUT" or "timeout" in row["detalle"].lower()
    ]
    skipped = [row for row in summary if row["estado"] == "SKIPPED_LIMIT"]
    errors = [
        row for row in summary
        if row["estado"] == "ERROR" or "error" in row["detalle"].lower()
    ]
    max_n = defaultdict(int)
    for row in completed:
        max_n[row["familia"]] = max(max_n[row["familia"]], int(row["n"]))
    overall_max_time = max(
        (float(row["tiempo_max_ms"]) for row in completed), default=0.0
    )
    overall_max_memory = max(
        (int(row["memoria_pico_max_bytes"]) for row in completed), default=0
    )
    lines = [
        "# Informe de pruebas de estrés",
        "",
        f"- Fecha: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"- Python: {platform.python_version()}",
        f"- Plataforma: {platform.platform()}",
        f"- Semilla base: {seed}; repeticiones por punto: {repetitions}.",
        "- Un calentamiento por punto. Generación previa al cronómetro.",
        "- Tiempo: `time.perf_counter()`; memoria: pico `tracemalloc` en una llamada aparte.",
        f"- Timeout duro por punto: {timeout:g} s. Los puntos fuera de los límites preventivos se marcan `SKIPPED_LIMIT`; los que exceden el timeout se terminan y registran.",
        "- Los tiempos no incluyen serialización de resultados ni salida de consola.",
        "- La memoria reportada es memoria Python rastreada, no RSS del proceso.",
        "- Dimensiones: n cuenta etapas en aceleración, V2 y V3, e interacciones candidatas en auditoría clásica, exacta y V1; V2 asocia una interacción por etapa. r cuenta categorías; B es presupuesto; m cuenta dependencias del DAG.",
        "- En auditoría, densidad es la probabilidad p usada al generar coberturas antes de reparar categorías sin cobertura; por eso la densidad final puede diferir ligeramente.",
        "",
        "## Resultado de la ejecución",
        "",
        f"- Puntos resumidos: {len(summary)}; puntos con mediciones: {len(completed)}.",
        f"- Timeouts: {len(timeouts)}; omitidos por límites: {len(skipped)}; errores: {len(errors)}.",
        f"- Mayor tiempo máximo observado: {overall_max_time:.6f} ms.",
        f"- Mayor pico de memoria observado: {overall_max_memory} bytes.",
        f"- Máximo n ejecutado por familia: {json.dumps(dict(max_n), sort_keys=True)}.",
        "",
        "## Parámetros y límites preventivos",
        "",
        f"- Límites aplicados: `{json.dumps(limits, sort_keys=True)}`.",
        "- Mochila: n=250..2000 con B=800; B=100..1600 con n=1000.",
        "- Voraz clásico: n=500..10000 con r=80; r=8..120 con n=5000; densidad p=0.01..0.25 con n=5000,r=80.",
        "- V1: algoritmo de importancia real, n=500..10000, r=80, p=0.08; pesos uniformes aleatorios enteros 1..100, forzando no uniformidad.",
        "- Exacta: n=250..4000 con r=8; r=4..14 con n=80. El límite se basa en n·2ʳ.",
        "- V2: n=4..12, r=2..6 y B=8..40 en barridos separados. La DP es dispersa; el código no expone un contador real de estados. Se registra la cota superior n(B+1)2ʳ, no estados observados.",
        "- V3: n=6..16; densidad 0.25..1.0 y B=10..50 en barridos separados con n=12. Se registran subconjuntos, podas por presupuesto y evaluaciones de ruta crítica.",
        "",
        "## Estadísticas por punto",
        "",
        "| Familia | Variable | Valor | n | r | B | m | Estado | Reps | Mediana ms | Mín ms | Máx ms | Memoria pico mediana bytes | Memoria pico máx bytes |",
        "|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary:
        med = "" if row["tiempo_mediana_ms"] == "" else f"{float(row['tiempo_mediana_ms']):.6f}"
        low = "" if row["tiempo_min_ms"] == "" else f"{float(row['tiempo_min_ms']):.6f}"
        high = "" if row["tiempo_max_ms"] == "" else f"{float(row['tiempo_max_ms']):.6f}"
        mem_med = "" if row["memoria_pico_mediana_bytes"] == "" else f"{float(row['memoria_pico_mediana_bytes']):.0f}"
        mem_max = "" if row["memoria_pico_max_bytes"] == "" else f"{float(row['memoria_pico_max_bytes']):.0f}"
        lines.append(
            f"| {row['familia']} | {row['variable']} | {row['valor_variable']} | "
            f"{row['n']} | {row['r']} | {row['B']} | {row['m']} | {row['estado']} | "
            f"{row['repeticiones_completadas']} | {med} | {low} | {high} | "
            f"{mem_med} | {mem_max} |"
        )
    lines.extend(["", "## Gráficas", ""])
    for png in pngs:
        lines.append(f"![{png.stem}]({png.name})")
    lines.extend([
        "",
        "## Complejidades y lectura",
        "",
        "- Mochila: Θ(n·B′) para la tabla; barridos separan n y B. La medición no extrapola más allá de los puntos ejecutados.",
        "- Voraz clásico: O(n·r·min(n,r)); las series separan n, r y densidad.",
        "- V1 ponderada: cada ronda evalúa interacciones y suma pesos marginales; se mantiene separada del voraz clásico. Los vectores de importancias medidos quedan en el CSV.",
        "- Exacta por categorías: Θ(n·2ʳ), con límites explícitos para el tamaño exponencial.",
        "- V2: cota superior O(n·(B+1)·2ʳ); el número real de estados no se afirma ni se instrumenta.",
        "- V3: O(2ⁿ·(n+m)) en peor caso; se limita a DAG pequeño/mediano y la poda presupuestaria puede reducir evaluaciones reales.",
        "- Las mediciones no prueban formalmente complejidad asintótica ni describen toda instancia posible.",
        "",
        "## Limitaciones observadas",
        "",
        f"- Puntos con timeout: {len(timeouts)}; omitidos preventivamente: {len(skipped)}; fallidos: {len(errors)}.",
        "- Las variantes exponenciales V2 y V3 no se someten a volúmenes masivos. El tamaño máximo configurado limita el espacio de búsqueda antes de ejecutar.",
        "- Los valores de tracemalloc excluyen memoria nativa de extensiones y no sustituyen RSS físico.",
        "",
        "## Reproducción",
        "",
        "```powershell",
        f".\\.venv\\Scripts\\python.exe -B -m ruta.pruebas_estres --salida resultados_estres --semilla {seed} --repeticiones {repetitions} --timeout-seconds {timeout:g}",
        "```",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def execute(output: Path, args: argparse.Namespace) -> int:
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"la carpeta de salida no está vacía: {output}")
    output.mkdir(parents=True, exist_ok=True)
    specs = _make_specs(args.semilla)
    rows = []
    for spec in specs:
        rows.extend(_execute_point(spec, args, args.repeticiones))

    summaries = _summarize(rows)
    _write_csv(output / "mediciones.csv", _MEASURE_COLUMNS, rows)
    _write_csv(output / "resumen.csv", _SUMMARY_COLUMNS, summaries)
    pngs = _graph_data(summaries, output, args.repeticiones)

    limits = {
        "max_dp_cells": args.max_dp_cells,
        "max_greedy_ops": args.max_greedy_ops,
        "max_exact_ops": args.max_exact_ops,
        "max_v2_states_upper_bound": args.max_v2_states,
        "max_v3_operations_upper_bound": args.max_v3_ops,
        "max_v3_n": args.max_v3_n,
        "timeout_seconds_per_point": args.timeout_seconds,
    }
    config = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "plataforma": platform.platform(),
        "semilla_base": args.semilla,
        "repeticiones": args.repeticiones,
        "calentamiento": 1,
        "tiempo": "time.perf_counter",
        "memoria": "tracemalloc en llamada separada; no RSS",
        "limites": limits,
        "puntos_planificados": len(specs),
        "mediciones_totales": len(rows),
        "puntos_con_timeout": sum(row["estado"] == "TIMEOUT" for row in rows),
        "puntos_omitidos": sum(row["estado"] == "SKIPPED_LIMIT" for row in rows),
        "puntos_fallidos": sum(row["estado"] == "ERROR" for row in rows),
        "tamanos": [
            {
                "familia": spec["familia"],
                "variable": spec["variable"],
                "valor": spec["valor_variable"],
                "n": spec["n"],
                "r": spec["r"],
                "B": spec["B"],
                "densidad": spec["densidad"],
                "semilla": spec["semilla"],
                "generador": spec["generador"],
            }
            for spec in specs
        ],
        "graficas": [path.name for path in pngs],
        "nota_estados_v2": "no observables sin modificar algoritmo; solo se reporta cota superior",
        "unidades_dimensiones": {
            "n": "etapas para aceleración, V2 y V3; interacciones para auditorías clásica, exacta y V1",
            "r": "categorías de riesgo",
            "B": "presupuesto en las unidades de costo del algoritmo",
            "m": "dependencias del DAG de V3",
            "densidad_auditoria": "probabilidad generadora antes de reparar categorías sin cobertura",
        },
    }
    (output / "configuracion.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _write_report(
        output / "informe_estres.md",
        args.semilla,
        args.repeticiones,
        args.timeout_seconds,
        summaries,
        pngs,
        limits,
    )
    return 1 if config["puntos_fallidos"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ejecuta pruebas de estrés controladas.")
    parser.add_argument("--salida", default="resultados_estres")
    parser.add_argument("--semilla", type=int, default=20261206)
    parser.add_argument("--repeticiones", type=int, default=3)
    parser.add_argument("--timeout-seconds", type=float, default=10.0)
    parser.add_argument("--max-dp-cells", type=int, default=2_000_000)
    parser.add_argument("--max-greedy-ops", type=int, default=100_000_000)
    parser.add_argument("--max-exact-ops", type=int, default=2_000_000)
    parser.add_argument("--max-v2-states", type=int, default=25_000)
    parser.add_argument("--max-v3-ops", type=int, default=10_000_000)
    parser.add_argument("--max-v3-n", type=int, default=16)
    args = parser.parse_args(argv)
    if args.repeticiones < 3:
        parser.error("--repeticiones debe ser al menos 3")
    if args.timeout_seconds <= 0:
        parser.error("--timeout-seconds debe ser positivo")
    if min(
        args.max_dp_cells, args.max_greedy_ops, args.max_exact_ops,
        args.max_v2_states, args.max_v3_ops, args.max_v3_n,
    ) <= 0:
        parser.error("todos los límites deben ser enteros positivos")
    result = execute(Path(args.salida), args)
    print(f"Pruebas de estrés guardadas en {Path(args.salida).resolve()}")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
