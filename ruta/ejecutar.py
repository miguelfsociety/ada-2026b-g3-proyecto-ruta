"""Ejecuta la solución (base y variantes) sobre uno o varios casos y guarda las evidencias.

Uso:
    python -m ruta.ejecutar casos/ --salida resultados/
    python -m ruta.ejecutar casos/caso_01.json --repeticiones 10

Por cada caso escribe en la carpeta de salida:
    <id>.json        resultado, tiempos y traza completa (formato máquina)
    <id>_traza.txt   la misma información en texto legible
y además un resumen.csv con una fila por caso y parte.

Partes: "aceleracion" (cadena, mochila), "aceleracion_dag" (variante 3),
"auditoria" (voraz de cobertura), "auditoria_ponderada" (variante 1) y
"presupuesto_conjunto" (variante 2). Se ejecutan las que el caso permite; si el
caso declara una variante (parametros.variante), solo las de esa variante.

Los tiempos se miden con time.perf_counter, solo sobre el algoritmo (sin
lectura de archivos ni escritura de resultados) y sin registrar traza; se
reporta la mediana y el mínimo de varias repeticiones. La traza se obtiene en
una ejecución adicional.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from . import __version__
from . import aceleracion, auditoria, conjunto, grafo
from .io_casos import ErrorDeFormato, cargar_caso, listar_casos
from .modelos import Caso


def _medir(funcion, repeticiones: int) -> dict:
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append((time.perf_counter() - inicio) * 1000.0)
    return {
        "mediana": round(statistics.median(tiempos), 6),
        "minimo": round(min(tiempos), 6),
        "mediciones": [round(t, 6) for t in tiempos],
    }


def _parte_aceleracion(caso: Caso, repeticiones: int) -> dict:
    inst = caso.aceleracion
    salida = {"instancia": {"n": inst.n, "presupuesto": inst.presupuesto,
                            "duracion_normal": inst.duracion_normal}}
    try:
        salida["tiempo_ms"] = _medir(lambda: aceleracion.resolver(inst), repeticiones)
        res = aceleracion.resolver(inst, registrar_traza=True)
    except aceleracion.PresupuestoDemasiadoGrande as e:
        salida["error"] = str(e)
        return salida
    salida["resultado"] = res.como_dict()
    salida["traza"] = res.traza
    return salida


def _parte_auditoria(caso: Caso, repeticiones: int, max_n_exacta: int,
                     max_r_exacta: int = auditoria.MAX_R_EXACTA) -> dict:
    inst = caso.auditoria
    salida = {"instancia": {"n": inst.n, "r": inst.r, "d": inst.d}}
    factible, faltan = auditoria.verificar_factibilidad(inst)
    salida["factible"] = factible
    if not factible:
        salida["error"] = f"instancia infactible: ninguna interacción cubre {faltan}"
        return salida
    salida["tiempo_ms"] = _medir(lambda: auditoria.voraz(inst), repeticiones)
    res = auditoria.voraz(inst, registrar_traza=True)
    salida["resultado"] = res.como_dict()
    salida["traza"] = res.traza

    inicio = time.perf_counter()
    opt, metodo = auditoria.optimo_exacto(inst, max_r=max_r_exacta, max_n=max_n_exacta)
    t_exacta = (time.perf_counter() - inicio) * 1000.0
    if opt is not None:
        k_opt = len(opt)
        salida["verificacion_exacta"] = {
            "metodo": metodo,
            "optimo": k_opt,
            "seleccion_optima": [inst.nombres_interacciones[j] for j in opt],
            "razon_voraz_sobre_optimo": round(res.tamano / k_opt, 6) if k_opt else 1.0,
            "cumple_cota_H_d": res.tamano <= res.cota_H_d * k_opt + 1e-9,
            "tiempo_ms": round(t_exacta, 6),
        }
    else:
        salida["verificacion_exacta"] = metodo
    return salida


def _parte_aceleracion_dag(caso: Caso, repeticiones: int, max_n_dag: int) -> dict:
    """Variante 3: ruta más larga en el DAG y luego qué acelerar (exacto y voraz)."""
    inst = caso.aceleracion
    salida = {"instancia": {"n": inst.n, "m": inst.m, "presupuesto": inst.presupuesto,
                            "suma_de_duraciones": inst.duracion_normal}}
    try:
        salida["tiempos_ms"] = {
            "ruta_mas_larga": _medir(lambda: grafo.ruta_mas_larga(inst), repeticiones),
            "exacto": _medir(lambda: grafo.exacta(inst, max_n_dag), repeticiones),
            "voraz": _medir(lambda: grafo.voraz_ruta_critica(inst), repeticiones),
        }
        res = grafo.resolver_dag(inst, max_n_dag, registrar_traza=True)
    except (aceleracion.PresupuestoDemasiadoGrande, grafo.FlujoConCiclo) as e:
        salida["error"] = str(e)
        return salida
    salida["tiempo_ms"] = salida["tiempos_ms"]["exacto"]
    resultado = {"duracion_sin_acelerar": res.duracion_sin_acelerar,
                 "ruta_critica_sin_acelerar": res.ruta_critica_sin_acelerar,
                 "metodo_exacto": res.metodo_exacto,
                 "voraz": grafo.solucion_como_dict(inst, res.voraz)}
    if res.exacto is not None:
        resultado["exacto"] = grafo.solucion_como_dict(inst, res.exacto)
        resultado["razon_voraz_sobre_optimo"] = (round(res.voraz.duracion / res.exacto.duracion, 6)
                                                 if res.exacto.duracion else 1.0)
    salida["resultado"] = resultado
    salida["traza"] = res.traza
    return salida


def _parte_auditoria_ponderada(caso: Caso, repeticiones: int, max_n_exacta: int,
                               max_r_exacta: int = auditoria.MAX_R_EXACTA) -> dict:
    """Variante 1: cobertura de costo mínimo con importancias (voraz de Chvátal y exacto)."""
    inst = caso.auditoria_ponderada
    salida = {"instancia": {"n": inst.n, "r": inst.r, "d": inst.d, "d_ponderado": inst.d_ponderado,
                            "W_importancia_total": inst.importancia_total,
                            "costos": dict(zip(inst.nombres_interacciones, inst.costos)),
                            "importancias": dict(zip(inst.categorias, inst.importancias))}}
    factible, faltan = auditoria.verificar_factibilidad(inst)
    salida["factible"] = factible
    if not factible:
        salida["error"] = f"instancia infactible: ninguna interacción cubre {faltan}"
        return salida
    salida["tiempo_ms"] = _medir(lambda: auditoria.voraz_ponderado(inst), repeticiones)
    res = auditoria.voraz_ponderado(inst, registrar_traza=True)
    salida["resultado"] = res.como_dict()
    salida["traza"] = res.traza

    inicio = time.perf_counter()
    opt, metodo = auditoria.optimo_exacto_ponderado(inst, max_r=max_r_exacta, max_n=max_n_exacta)
    t_exacta = (time.perf_counter() - inicio) * 1000.0
    if opt is not None:
        c_opt = auditoria.costo_de(inst, opt)
        salida["verificacion_exacta"] = {
            "metodo": metodo,
            "costo_optimo": c_opt,
            "seleccion_optima": [inst.nombres_interacciones[j] for j in opt],
            "razon_voraz_sobre_optimo": round(res.costo / c_opt, 6) if c_opt else 1.0,
            "cumple_cota_H_d_ponderado": res.costo <= res.cota_H * c_opt + 1e-9,
            "tiempo_ms": round(t_exacta, 6),
        }
    else:
        salida["verificacion_exacta"] = metodo
    return salida


def _parte_conjunto(caso: Caso, repeticiones: int, max_n_exacta: int, max_r_exacta: int,
                    max_n_dag: int) -> dict:
    """Variante 2: un solo presupuesto para auditar y acelerar."""
    flujo = caso.flujo
    aud = caso.auditoria_ponderada or caso.auditoria
    B = caso.presupuesto_conjunto
    salida = {"instancia": {"n_etapas": flujo.n, "m_aristas": flujo.m, "flujo_es_cadena": flujo.es_cadena,
                            "n_interacciones": aud.n, "r": aud.r, "presupuesto_conjunto": B}}
    factible, faltan = auditoria.verificar_factibilidad(aud)
    if not factible:
        salida["error"] = f"instancia infactible: ninguna interacción cubre {faltan}"
        return salida
    args_exacto = dict(max_r=max_r_exacta, max_n=max_n_exacta, max_n_dag=max_n_dag)
    try:
        salida["tiempos_ms"] = {
            "exacto": _medir(lambda: conjunto.exacto(flujo, aud, B, **args_exacto), repeticiones),
            "aproximado": _medir(lambda: conjunto.aproximado(flujo, aud, B, max_n_dag), repeticiones),
        }
        exacto = conjunto.exacto(flujo, aud, B, **args_exacto, registrar_traza=True)
        aprox = conjunto.aproximado(flujo, aud, B, max_n_dag, registrar_traza=True)
    except aceleracion.PresupuestoDemasiadoGrande as e:
        salida["error"] = str(e)
        return salida
    salida["tiempo_ms"] = salida["tiempos_ms"]["exacto"]
    resultado = {"hipotesis": conjunto.HIPOTESIS, "aproximado": aprox.como_dict(B)}
    traza = {"aproximado": aprox.traza | {"decisiones_por_etapa": conjunto.decisiones_por_etapa(flujo, aud, aprox)}}
    if exacto is not None:
        resultado["exacto"] = exacto.como_dict(B)
        traza["exacto"] = exacto.traza | {"decisiones_por_etapa": conjunto.decisiones_por_etapa(flujo, aud, exacto)}
        inicio = time.perf_counter()
        ver = conjunto.verificar_por_enumeracion(flujo, aud, B)
        if ver is not None:
            ver["tiempo_ms"] = round((time.perf_counter() - inicio) * 1000.0, 6)
            ver["coincide_con_el_exacto"] = (ver["factible"] == exacto.factible and
                                             (not ver["factible"] or ver["duracion_optima"] == exacto.duracion_minima))
            resultado["verificacion_por_enumeracion"] = ver
        else:
            resultado["verificacion_por_enumeracion"] = (
                f"omitida: más de {conjunto.MAX_N_VERIFICACION} etapas o candidatas de auditoría")
        if exacto.factible and aprox.factible:
            resultado["comparacion"] = {
                "presupuesto_total_B": B,
                "costo_cobertura_optima_C_asterisco": exacto.costo_auditoria,
                "presupuesto_restante_B_asterisco": exacto.presupuesto_aceleracion,
                "costo_cobertura_voraz_Cv": aprox.costo_auditoria,
                "presupuesto_restante_Bv": aprox.presupuesto_aceleracion,
                "sobrecosto_de_auditoria_del_voraz": aprox.costo_auditoria - exacto.costo_auditoria,
                "presupuesto_que_pierde_la_aceleracion": exacto.presupuesto_aceleracion - aprox.presupuesto_aceleracion,
                "reduccion_temporal_optima_con_B_asterisco": exacto.reduccion_temporal,
                "reduccion_temporal_con_Bv": aprox.reduccion_temporal,
                "reduccion_temporal_perdida": (None if exacto.reduccion_temporal is None or aprox.reduccion_temporal is None
                                               else exacto.reduccion_temporal - aprox.reduccion_temporal),
                "duracion_extra_por_usar_el_voraz": aprox.duracion_minima - exacto.duracion_minima,
            }
    else:
        resultado["exacto"] = "omitido: no hay un método exacto de cobertura viable (ver --max-r-exacta)"
    salida["resultado"] = resultado
    salida["traza"] = traza
    return salida


# Partes que usa cada variante declarada en el formato de la docente
PARTES_POR_VARIANTE = {
    "auditoria_ponderada": {"auditoria", "auditoria_ponderada"},
    "presupuesto_conjunto": {"presupuesto_conjunto"},
    "paralelo_sin_cruce": {"aceleracion_dag"},
    "paralelo_con_cruces": {"aceleracion_dag"},
}


def partes_a_ejecutar(caso: Caso) -> list[str]:
    """Partes aplicables al caso; si declara una variante conocida, solo las de esa variante."""
    aplicables = []
    if caso.aceleracion is not None:
        aplicables.append("aceleracion" if caso.aceleracion.es_cadena else "aceleracion_dag")
    if caso.auditoria is not None:
        aplicables.append("auditoria")
    if caso.auditoria_ponderada is not None:
        aplicables.append("auditoria_ponderada")
    if caso.presupuesto_conjunto is not None:
        aplicables.append("presupuesto_conjunto")
    pedidas = PARTES_POR_VARIANTE.get(caso.variante or "")
    if pedidas:
        elegidas = [p for p in aplicables if p in pedidas]
        if elegidas:
            return elegidas
    return aplicables


def ejecutar_caso(caso: Caso, repeticiones: int, max_n_exacta: int,
                  max_r_exacta: int = auditoria.MAX_R_EXACTA,
                  max_n_dag: int = grafo.MAX_N_EXACTA_DAG) -> dict:
    partes = partes_a_ejecutar(caso)
    salida: dict = {
        "caso": caso.id,
        "archivo": caso.origen,
        "formato": caso.formato,
        "variante": caso.variante,
        "partes": partes,
        "notas_lectura": caso.notas,
        "version_codigo": __version__,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "plataforma": platform.platform(),
        "repeticiones": repeticiones,
    }
    if "aceleracion" in partes:
        salida["aceleracion"] = _parte_aceleracion(caso, repeticiones)
    if "aceleracion_dag" in partes:
        salida["aceleracion_dag"] = _parte_aceleracion_dag(caso, repeticiones, max_n_dag)
    if "auditoria" in partes:
        salida["auditoria"] = _parte_auditoria(caso, repeticiones, max_n_exacta, max_r_exacta)
    if "auditoria_ponderada" in partes:
        salida["auditoria_ponderada"] = _parte_auditoria_ponderada(caso, repeticiones, max_n_exacta, max_r_exacta)
    if "presupuesto_conjunto" in partes:
        salida["presupuesto_conjunto"] = _parte_conjunto(caso, repeticiones, max_n_exacta, max_r_exacta, max_n_dag)
    return salida


# ---------------------------------------------------------------- texto legible

def _tabla_texto(tabla: list[list], encabezado: str) -> list[str]:
    ancho = max(len(str(x)) for fila in tabla for x in fila)
    ancho = max(ancho, len(str(len(tabla[0]) - 1)))
    lineas = [encabezado,
              "      b = " + " ".join(str(b).rjust(ancho) for b in range(len(tabla[0])))]
    for i, fila in enumerate(tabla):
        lineas.append(f"  i = {i:<3} " + " ".join(str(x).rjust(ancho) for x in fila))
    return lineas


def _tiempos_texto(a: dict) -> str:
    return "; ".join(f"{k} mediana = {v['mediana']}, mínimo = {v['minimo']}" for k, v in a["tiempos_ms"].items())


def _rutas_legibles(titulo: str, datos: dict, sufijo: str = "") -> list[str]:
    rutas = datos.get("rutas_criticas" + sufijo, [])
    total = datos.get("numero_de_rutas_criticas" + sufijo, len(rutas))
    extra = f" (se listan {len(rutas)})" if total > len(rutas) else ""
    return [f"{titulo}: {total}{extra}"] + [f"      {' -> '.join(r)}" for r in rutas]


def _legible_dag(a: dict) -> list[str]:
    L = ["=== Variante 3: etapas en paralelo (ruta más larga en el DAG y aceleración) ===",
         f"n = {a['instancia']['n']} etapas, m = {a['instancia']['m']} aristas, "
         f"presupuesto B = {a['instancia']['presupuesto']}"]
    if "error" in a:
        return L + [f"ERROR: {a['error']}", ""]
    res, tr = a["resultado"], a["traza"]
    rl = tr["ruta_mas_larga_sin_acelerar"]
    L.append(f"Orden topológico: {', '.join(tr['orden_topologico'])}")
    L.append("Paso 1. Ruta más larga sin acelerar (programación dinámica sobre el orden topológico, Θ(n + m)):")
    L.append("  etapa   ES     EF     LS     holgura")
    for e in rl["etapas"]:
        L.append(f"  {e['id']:<6} {e['ES']:<6} {e['EF']:<6} {e['LS']:<6} {e['holgura']}"
                 + ("   crítica" if abs(e["holgura"]) < 1e-9 else ""))
    L.append(f"  Ruta crítica: {' -> '.join(rl['ruta_critica'])}; duración = {rl['duracion']}")
    L += _rutas_legibles("  Rutas críticas", rl)
    L.append("Paso 2. Qué acelerar:")
    if "exacto" in res:
        ex, tx = res["exacto"], tr.get("exacto", {})
        L.append(f"  Exacto ({ex['metodo']}): acelerar {ex['etapas_aceleradas_id']}, costo {ex['costo_total']} "
                 f"<= B = {ex['presupuesto']}; duración mínima = {ex['duracion_minima']}")
        if "f_flujo_completo" in tx:
            L.append(f"    reducciones en serie = {tx['reducciones_en_serie']}, en paralelo = "
                     f"{tx['reducciones_en_paralelo']}, convoluciones = {tx['convoluciones_calculadas']}")
            L.append(f"    f(b) del flujo completo, b = 0..B': {tx['f_flujo_completo']}")
            if tx.get("aceleradas_antes_de_podar") != ex["etapas_aceleradas_id"]:
                L.append(f"    antes de podar aceleraciones inútiles: {tx['aceleradas_antes_de_podar']}")
        if "subconjuntos_evaluados" in tx:
            if tx.get("motivo"):
                L.append(f"    {tx['motivo']}")
            L.append(f"    subconjuntos evaluados = {tx['subconjuntos_evaluados']} de {tx['subconjuntos_posibles']}")
        L += _rutas_legibles("    Rutas críticas después", tx, "_despues")
        L.append(f"    verificación: {tx.get('verificacion')}")
    else:
        L.append(f"  Exacto: {res['metodo_exacto']}")
    vz, tv = res["voraz"], tr["voraz"]
    L.append(f"  Voraz sobre la ruta crítica: acelerar {vz['etapas_aceleradas_id']}, costo {vz['costo_total']}; "
             f"duración = {vz['duracion_minima']}")
    for p in tv["elecciones"]:
        L.append(f"    paso {p['paso']}: {p['etapa']} (costo {p['costo']}) reduce {p['reduccion_ruta_critica']}"
                 f" -> duración {p['duracion']}; queda {p['presupuesto_restante']}")
    L += _rutas_legibles("    Rutas críticas al parar", tv, "_despues")
    L.append(f"    parada: {tv['motivo_de_parada']}; verificación: {tv['verificacion']}")
    if "razon_voraz_sobre_optimo" in res:
        L.append(f"  Razón voraz/óptimo (duración) = {res['razon_voraz_sobre_optimo']}")
    L.append(f"Tiempos (ms): {_tiempos_texto(a)}")
    return L + [""]


def _legible_ponderada(a: dict) -> list[str]:
    ins = a["instancia"]
    L = ["=== Variante 1: cobertura de auditoría ponderada (costo e importancia) ===",
         f"n = {ins['n']} candidatas, r = {ins['r']} categorías, d_w = máx importancia por candidata = "
         f"{ins['d_ponderado']}, W = {ins['W_importancia_total']}",
         f"Costos: {ins['costos']}", f"Importancias: {ins['importancias']}"]
    if "error" in a:
        return L + [f"ERROR: {a['error']}", ""]
    res, tr = a["resultado"], a["traza"]
    L.append("Elecciones del voraz (menor costo por unidad de importancia nueva):")
    for p in tr["elecciones"]:
        L.append(f"  paso {p['paso']}: {p['interaccion']} costo {p['costo']} cubre {p['categorias_nuevas']} "
                 f"(importancia {p['importancia_nueva']}, costo/importancia = {p['costo_por_importancia']}); "
                 f"quedan {p['categorias_restantes']}")
    L.append(f"Interacciones auditadas: {res['interacciones_auditadas']}; costo total = {res['costo_total']}")
    L.append(f"Cota adaptada: H(d_w) = {tr['cota']['H_d_ponderado']} (<= H(W) = {tr['cota']['H_W']}); "
             f"verificación: {tr['verificacion']}")
    ve = a["verificacion_exacta"]
    if isinstance(ve, dict):
        L.append(f"Óptimo exacto ({ve['metodo']}): costo {ve['costo_optimo']} -> {ve['seleccion_optima']}; "
                 f"razón voraz/óptimo = {ve['razon_voraz_sobre_optimo']}; cumple la cota: "
                 f"{ve['cumple_cota_H_d_ponderado']}")
    else:
        L.append(f"Verificación exacta: {ve}")
    L.append(f"Tiempo voraz (ms): mediana = {a['tiempo_ms']['mediana']}, mínimo = {a['tiempo_ms']['minimo']}")
    return L + [""]


def _legible_plan(nombre: str, p: dict | str) -> list[str]:
    if isinstance(p, str):
        return [f"  {nombre}: {p}"]
    L = [f"  {nombre}: auditar {p['interacciones_auditadas']} ({p['metodo_auditoria']}), costo {p['costo_auditoria']}"]
    if not p["factible"]:
        return L + [f"    infactible: {p['motivo']}"]
    L += [f"    quedan {p['presupuesto_para_acelerar']} para acelerar ({p['metodo_aceleracion']}): "
          f"{p['etapas_aceleradas_id']}, costo {p['costo_aceleracion']}",
          f"    costo total = {p['costo_total']}; duración {p['duracion_normal']} -> {p['duracion_minima']}"]
    if p.get("reduccion_temporal") is not None:
        L.append(
            f"    DP[n][Brest] = {p['reduccion_temporal']}; "
            f"última fila DP[n][b] conservada para b=0..{len(p.get('ultima_fila_dp', [])) - 1}"
        )
    return L


def _tabla_decisiones(filas: list[dict] | None) -> list[str]:
    if not filas:
        return []
    L = ["    etapa   auditar             acelerar  c.aud  c.acel  riesgos nuevos"]
    for f in filas:
        L.append(f"    {f['etapa']:<7} {f['auditar'] or '-':<19} {'sí' if f['acelerar'] else '-':<9} "
                 f"{f['costo_auditoria']:<6} {f['costo_aceleracion']:<7} {', '.join(f['riesgos_nuevos']) or '-'}")
    if any(f["auditar"] and not f["riesgos_nuevos"] for f in filas):
        L.append("    (riesgos nuevos en orden de etapa; una etapa auditada sin riesgos nuevos es una "
                 "auditoría redundante: otras ya cubren lo que ella cubre)")
    return L


def _legible_conjunto(a: dict) -> list[str]:
    ins = a["instancia"]
    L = ["=== Variante 2: presupuesto conjunto para acelerar y auditar ===",
         f"{ins['n_etapas']} etapas ({'cadena' if ins['flujo_es_cadena'] else 'DAG'}), "
         f"{ins['n_interacciones']} interacciones, r = {ins['r']}, presupuesto conjunto B = {ins['presupuesto_conjunto']}"]
    if "error" in a:
        return L + [f"ERROR: {a['error']}", ""]
    res, tr = a["resultado"], a["traza"]
    L.append(f"Hipótesis: {res['hipotesis']}")
    L.append("Primero la cobertura (obligatoria) y luego la aceleración con lo que sobra:")
    L += _legible_plan("Exacto (cobertura de costo mínimo)", res["exacto"])
    L += _tabla_decisiones(tr.get("exacto", {}).get("decisiones_por_etapa"))
    L += _legible_plan("Aproximado (voraz de cobertura)", res["aproximado"])
    L += _tabla_decisiones(tr["aproximado"].get("decisiones_por_etapa"))
    ver = res.get("verificacion_por_enumeracion")
    if isinstance(ver, dict):
        detalle = (f"duración óptima {ver['duracion_optima']}" if ver["factible"] else "infactible")
        L.append(f"  Verificación por enumeración ({ver.get('auditorias_enumeradas', '-')} auditorías x "
                 f"{ver.get('aceleraciones_enumeradas', '-')} aceleraciones): {detalle}; coincide con el "
                 f"exacto: {ver['coincide_con_el_exacto']}")
    elif ver:
        L.append(f"  Verificación por enumeración: {ver}")
    if "comparacion" in res:
        cmp = res["comparacion"]
        L.append(f"  El voraz gasta {cmp['sobrecosto_de_auditoria_del_voraz']} más en auditoría, la aceleración "
                 f"pierde {cmp['presupuesto_que_pierde_la_aceleracion']} de presupuesto y la duración aumenta "
                 f"{cmp['duracion_extra_por_usar_el_voraz']}")
        if cmp.get("reduccion_temporal_perdida") is not None:
            L.append(
                f"  B={cmp['presupuesto_total_B']}; C*={cmp['costo_cobertura_optima_C_asterisco']}, "
                f"B*={cmp['presupuesto_restante_B_asterisco']}; "
                f"Cv={cmp['costo_cobertura_voraz_Cv']}, Bv={cmp['presupuesto_restante_Bv']}; "
                f"DP[n][B*]={cmp['reduccion_temporal_optima_con_B_asterisco']}, "
                f"DP[n][Bv]={cmp['reduccion_temporal_con_Bv']}; "
                f"reducción perdida={cmp['reduccion_temporal_perdida']}"
            )
    L.append(f"Tiempos (ms): {_tiempos_texto(a)}")
    return L + [""]


def traza_legible(r: dict) -> str:
    L = [f"Caso: {r['caso']}   (código v{r['version_codigo']}, {r['fecha']}, Python {r['python']})",
         f"Archivo: {r['archivo']} (formato {r.get('formato', 'propio')})"]
    if r.get("variante"):
        L.append(f"Variante declarada: {r['variante']}")
    if r.get("partes"):
        L.append(f"Partes ejecutadas: {', '.join(r['partes'])}")
    if r.get("notas_lectura"):
        L.append("Notas de lectura:")
        L += [f"  - {nota}" for nota in r["notas_lectura"]]
    L.append("")

    if "aceleracion" in r:
        a = r["aceleracion"]
        L.append("=== Parte 1: aceleración de la cadena (programación dinámica) ===")
        L.append(f"n = {a['instancia']['n']} etapas, presupuesto B = {a['instancia']['presupuesto']}, "
                 f"duración normal = {a['instancia']['duracion_normal']}")
        if "error" in a:
            L += [f"ERROR: {a['error']}", ""]
        else:
            res, tr = a["resultado"], a["traza"]
            L.append(f"Presupuesto efectivo B' = {tr['presupuesto_efectivo']}; tabla "
                     f"{tr['dimension_tabla'][0]} x {tr['dimension_tabla'][1]}; "
                     f"celdas calculadas = {tr['celdas_calculadas']}; "
                     f"celdas donde la etapa cabe = {tr['celdas_donde_la_etapa_cabe']}")
            if isinstance(tr.get("tabla_DP"), list):
                L += _tabla_texto(tr["tabla_DP"], "Tabla DP[i][b] (mayor reducción con etapas 1..i y presupuesto b):")
                L += _tabla_texto([[0] * len(tr["decisiones_tabla"][0])] + tr["decisiones_tabla"],
                                  "Decisiones (1 = el máximo eligió acelerar la etapa i; fila 0 sin decisión):")
            else:
                L.append(f"Tabla DP: {tr['tabla_DP']}")
            L.append("Reconstrucción (de la última etapa a la primera):")
            for p in tr["decisiones_reconstruccion"]:
                etiqueta = f"{p['etapa']:>3}" + (f" ({p['id']})" if p.get("id") else "")
                L.append(f"  etapa {etiqueta}: b = {p['b']}, DP[i][b] = {p['DP[i][b]']}, "
                         f"DP[i-1][b] = {p['DP[i-1][b]']} -> {p['decision']} (b siguiente = {p['b_siguiente']})")
            if "etapas_aceleradas_id" in res:
                L.append(f"Etapas aceleradas: {res['etapas_aceleradas_id']} "
                         f"(posiciones {res['etapas_aceleradas']})")
            else:
                L.append(f"Etapas aceleradas: {res['etapas_aceleradas']}")
            L.append(f"Costo total = {res['costo_total']} <= B = {res['presupuesto']}; "
                     f"reducción = {res['reduccion_total']}; duración mínima = {res['duracion_minima']}")
            L.append(f"Verificación: {tr['verificacion']}")
            L.append(f"Tiempo (ms): mediana = {a['tiempo_ms']['mediana']}, mínimo = {a['tiempo_ms']['minimo']}")
            L.append("")

    if "auditoria" in r:
        a = r["auditoria"]
        L.append("=== Parte 2: cobertura de auditoría (voraz) ===")
        L.append(f"n = {a['instancia']['n']} interacciones, r = {a['instancia']['r']} categorías, "
                 f"d = {a['instancia']['d']}")
        if "error" in a:
            L += [f"ERROR: {a['error']}", ""]
        else:
            res, tr = a["resultado"], a["traza"]
            L.append("Factibilidad verificada: la unión de todas las interacciones cubre las r categorías.")
            L.append("Elecciones del voraz:")
            for p in tr["elecciones"]:
                L.append(f"  paso {p['paso']}: interacción {p['interaccion']} cubre {p['cantidad_nuevas']} "
                         f"nuevas {p['categorias_nuevas']}; quedan {p['categorias_restantes']}")
            L.append(f"Interacciones auditadas: {res['interacciones_auditadas']} "
                     f"({res['numero_de_auditorias']} auditorías)")
            L.append(f"Verificación: {tr['verificacion']}")
            ve = a["verificacion_exacta"]
            if isinstance(ve, dict):
                L.append(f"Óptimo exacto ({ve['metodo']}): {ve['optimo']} -> {ve['seleccion_optima']}; "
                         f"razón voraz/óptimo = {ve['razon_voraz_sobre_optimo']}; "
                         f"cota H(d) = {res['cota_H_d']}; cumple la cota: {ve['cumple_cota_H_d']}")
            else:
                L.append(f"Verificación exacta: {ve}")
            L.append(f"Tiempo voraz (ms): mediana = {a['tiempo_ms']['mediana']}, mínimo = {a['tiempo_ms']['minimo']}")
            L.append("")

    if "aceleracion_dag" in r:
        L += _legible_dag(r["aceleracion_dag"])
    if "auditoria_ponderada" in r:
        L += _legible_ponderada(r["auditoria_ponderada"])
    if "presupuesto_conjunto" in r:
        L += _legible_conjunto(r["presupuesto_conjunto"])
    return "\n".join(L)


# ---------------------------------------------------------------- programa

def _fila_resumen(r: dict, parte: str) -> dict:
    a = r[parte]
    fila = {"caso": r["caso"], "parte": parte, "version_codigo": r["version_codigo"]}
    if parte == "aceleracion":
        fila.update(n=a["instancia"]["n"], B_o_r=a["instancia"]["presupuesto"])
        if "error" in a:
            fila.update(resultado="ERROR", detalle=a["error"])
        else:
            res = a["resultado"]
            fila.update(resultado=res["duracion_minima"],
                        detalle=f"acelerar {res.get('etapas_aceleradas_id', res['etapas_aceleradas'])}; "
                                f"costo {res['costo_total']}; "
                                f"reducción {res['reduccion_total']}")
    elif parte == "aceleracion_dag":
        fila.update(n=a["instancia"]["n"], B_o_r=a["instancia"]["presupuesto"])
        if "error" in a:
            fila.update(resultado="ERROR", detalle=a["error"])
        else:
            res = a["resultado"]
            ex, vz = res.get("exacto"), res["voraz"]
            fila.update(resultado=ex["duracion_minima"] if ex else vz["duracion_minima"],
                        detalle=f"sin acelerar {res['duracion_sin_acelerar']}; "
                                + (f"exacto acelerar {ex['etapas_aceleradas_id']} costo {ex['costo_total']} "
                                   f"({ex['metodo']}); " if ex else f"exacto {res['metodo_exacto']}; ")
                                + f"voraz {vz['duracion_minima']} acelerando {vz['etapas_aceleradas_id']}")
    elif parte == "auditoria_ponderada":
        fila.update(n=a["instancia"]["n"], B_o_r=a["instancia"]["r"])
        if "error" in a:
            fila.update(resultado="ERROR", detalle=a["error"])
        else:
            res = a["resultado"]
            ve = a["verificacion_exacta"]
            extra = (f"; óptimo costo {ve['costo_optimo']} {ve['seleccion_optima']} ({ve['metodo']})"
                     if isinstance(ve, dict) else f"; {ve}")
            fila.update(resultado=res["costo_total"],
                        detalle=f"voraz auditar {res['interacciones_auditadas']}{extra}")
    elif parte == "presupuesto_conjunto":
        fila.update(n=a["instancia"]["n_etapas"], B_o_r=a["instancia"]["presupuesto_conjunto"])
        if "error" in a:
            fila.update(resultado="ERROR", detalle=a["error"])
        else:
            res = a["resultado"]
            ex, ap = res["exacto"], res["aproximado"]

            def resumen(p):
                if isinstance(p, str):
                    return p
                if not p["factible"]:
                    return f"infactible ({p['motivo']})"
                return (f"auditar {p['interacciones_auditadas']} ({p['costo_auditoria']}) + acelerar "
                        f"{p['etapas_aceleradas_id']} ({p['costo_aceleracion']}) -> {p['duracion_minima']}")
            mejor = ex if isinstance(ex, dict) else ap
            fila.update(resultado=mejor.get("duracion_minima", "INFACTIBLE"),
                        detalle=f"exacto: {resumen(ex)}; voraz: {resumen(ap)}")
    else:
        fila.update(n=a["instancia"]["n"], B_o_r=a["instancia"]["r"])
        if "error" in a:
            fila.update(resultado="ERROR", detalle=a["error"])
        else:
            res = a["resultado"]
            ve = a["verificacion_exacta"]
            extra = f"; óptimo {ve['optimo']} ({ve['metodo']})" if isinstance(ve, dict) else f"; {ve}"
            fila.update(resultado=res["numero_de_auditorias"],
                        detalle=f"auditar {res['interacciones_auditadas']}{extra}")
    t = a.get("tiempo_ms")
    fila.update(tiempo_mediana_ms=t["mediana"] if t else "", tiempo_min_ms=t["minimo"] if t else "")
    return fila


_RESERVADOS_WINDOWS = {"CON", "PRN", "AUX", "NUL", *(f"COM{k}" for k in range(1, 10)),
                       *(f"LPT{k}" for k in range(1, 10))}


def nombre_archivo(caso_id: str) -> str:
    """Convierte el id de un caso en un nombre de archivo válido en Windows, Linux y macOS."""
    nombre = "".join("_" if ch in '<>:"/\\|?*' or ord(ch) < 32 else ch for ch in caso_id)
    nombre = nombre.strip(" .") or "caso"
    if nombre.split(".")[0].upper() in _RESERVADOS_WINDOWS:
        nombre = "_" + nombre
    return nombre


def _entero_positivo(texto: str) -> int:
    valor = int(texto)
    if valor < 1:
        raise argparse.ArgumentTypeError(f"debe ser un entero >= 1, se recibió {valor}")
    return valor


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Proyecto Ruta (Grupo 3): solución base y variantes.")
    p.add_argument("rutas", nargs="*", default=["casos"], help="archivos .json o carpetas de casos")
    p.add_argument("--salida", default="resultados", help="carpeta para las evidencias")
    p.add_argument("--repeticiones", type=_entero_positivo, default=5,
                   help="repeticiones para medir el tiempo (>= 1)")
    p.add_argument("--max-r-exacta", type=int, default=auditoria.MAX_R_EXACTA,
                   help="r máximo para el óptimo exacto de auditoría por programación dinámica "
                        "sobre subconjuntos de categorías (-1 para desactivar)")
    p.add_argument("--max-n-exacta", type=int, default=auditoria.MAX_N_EXACTA,
                   help="n máximo para el óptimo exacto de auditoría por fuerza bruta, que se usa "
                        "si r supera el límite anterior (-1 para desactivar)")
    p.add_argument("--max-n-exacta-dag", type=int, default=grafo.MAX_N_EXACTA_DAG,
                   help="n máximo para el óptimo exacto de aceleración por fuerza bruta en un flujo "
                        "que no es serie-paralelo (-1 para desactivar)")
    args = p.parse_args(argv)

    archivos = listar_casos(args.rutas)
    if not archivos:
        print("No se encontraron casos .json", file=sys.stderr)
        return 1
    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)

    filas, errores = [], 0
    usados: set[str] = set()  # en minúsculas: Windows no distingue mayúsculas en nombres de archivo
    for archivo in archivos:
        try:
            caso = cargar_caso(archivo)
        except (ErrorDeFormato, OSError) as e:
            errores += 1
            print(f"[ERROR] {archivo}: {e}", file=sys.stderr)
            filas.append({"caso": archivo.stem, "parte": "lectura", "resultado": "ERROR", "detalle": str(e)})
            continue
        base = nombre = nombre_archivo(caso.id)
        k = 2
        while nombre.lower() in usados:
            nombre, k = f"{base}_{k}", k + 1
        usados.add(nombre.lower())
        if nombre != caso.id:
            print(f"[AVISO] {archivo}: el caso '{caso.id}' se guarda como '{nombre}' "
                  "(id repetido o con caracteres no válidos en un nombre de archivo)", file=sys.stderr)
        r = ejecutar_caso(caso, args.repeticiones, args.max_n_exacta, args.max_r_exacta,
                          args.max_n_exacta_dag)
        (salida / f"{nombre}.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        (salida / f"{nombre}_traza.txt").write_text(traza_legible(r), encoding="utf-8")
        for parte in ("aceleracion", "aceleracion_dag", "auditoria", "auditoria_ponderada",
                      "presupuesto_conjunto"):
            if parte in r:
                filas.append(_fila_resumen(r, parte))
        print(f"[OK] {caso.id}")

    campos = ["caso", "parte", "version_codigo", "n", "B_o_r", "resultado",
              "tiempo_mediana_ms", "tiempo_min_ms", "detalle"]
    with open(salida / "resumen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    print(f"Evidencias en {salida}/ ({len(archivos) - errores} casos procesados, {errores} con error)")
    return 0 if errores == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
