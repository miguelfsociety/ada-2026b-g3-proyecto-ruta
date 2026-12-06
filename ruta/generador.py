"""Generador reproducible de casos sintéticos (semilla fija).

Uso:
    python -m ruta.generador --id caso_10 --n 12 --B 40 --interacciones 10 \
        --categorias 15 --semilla 7 --salida casos/
    python -m ruta.generador --id dag_01 --n 12 --B 40 --interacciones 10 \
        --categorias 8 --semilla 3 --flujo serie_paralelo --costos-auditoria \
        --importancias --presupuesto-conjunto 60 --salida casos/

Parte 1: t_i en [1, tmax], d_i en [0, t_i], c_i en [1, cmax].
Parte 2: cada interacción cubre cada categoría con probabilidad p; luego toda
categoría que haya quedado sin cubrir se asigna a una interacción al azar, para
que la instancia sea factible.

Variantes (opcionales; sin ellas el caso es idéntico al de la versión 0.2.0):
- Flujo "serie_paralelo": bloques con una sola entrada y una sola salida que se
  componen en serie o se abren en ramas paralelas que se vuelven a juntar
  (sin cruces). Flujo "general": cada etapa depende de 1 a `grado` etapas
  anteriores elegidas al azar (aparecen cruces entre ramas).
- Costos de auditoría en [1, cmax_aud] e importancias en [1, wmax].
- Presupuesto conjunto para acelerar y auditar.
Los valores de las variantes salen de un generador aparte (semilla derivada),
para no alterar los casos que ya existían.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

FLUJOS = ("cadena", "serie_paralelo", "general")


def _bloque_sp(etapas: list[int], rng: random.Random, aristas: list[tuple[int, int]]) -> tuple[int, int]:
    """Arma un bloque serie-paralelo con las etapas dadas; devuelve (entrada, salida)."""
    if len(etapas) == 1:
        return etapas[0], etapas[0]
    if len(etapas) >= 4 and rng.random() < 0.5:
        # bifurcación: la primera etapa abre ramas que se juntan en la última
        abre, junta, medio = etapas[0], etapas[-1], etapas[1:-1]
        k = rng.randint(2, min(4, len(medio)))
        cortes = sorted(rng.sample(range(1, len(medio)), k - 1))
        for a, b in zip([0] + cortes, cortes + [len(medio)]):
            entrada, salida = _bloque_sp(medio[a:b], rng, aristas)
            aristas.append((abre, entrada))
            aristas.append((salida, junta))
        return abre, junta
    # serie: dos bloques, uno detrás del otro
    corte = rng.randint(1, len(etapas) - 1)
    e1, s1 = _bloque_sp(etapas[:corte], rng, aristas)
    e2, s2 = _bloque_sp(etapas[corte:], rng, aristas)
    aristas.append((s1, e2))
    return e1, s2


def generar_dag(n: int, semilla: int, tipo: str = "general", grado: int = 2) -> list[list[int]]:
    """Aristas (índices desde 1) de un flujo acíclico con n etapas."""
    rng = random.Random(semilla * 1_000_003 + 17)
    aristas: list[tuple[int, int]] = []
    if n <= 1 or tipo == "cadena":
        aristas = [(i, i + 1) for i in range(n - 1)]
    elif tipo == "serie_paralelo":
        _bloque_sp(list(range(n)), rng, aristas)
        aristas = [(u + 1, v + 1) for u, v in aristas]
    elif tipo == "general":
        for v in range(2, n + 1):
            for u in sorted(rng.sample(range(1, v), min(v - 1, rng.randint(1, grado)))):
                aristas.append((u, v))
    else:
        raise ValueError(f"tipo de flujo desconocido: {tipo} (use {FLUJOS})")
    return [list(a) for a in aristas]


def generar_caso(caso_id: str, n: int, B: int, n_inter: int, r: int, semilla: int,
                 tmax: int = 20, cmax: int = 10, p: float = 0.25, flujo: str = "cadena",
                 grado: int = 2, costos_auditoria: bool = False, cmax_aud: int = 10,
                 importancias: bool = False, wmax: int = 5,
                 presupuesto_conjunto: int | None = None) -> dict:
    rng = random.Random(semilla)
    etapas = []
    for _ in range(n):
        t = rng.randint(1, tmax)
        etapas.append({"t": t, "c": rng.randint(1, cmax), "d": rng.randint(0, t)})

    cubre = [set() for _ in range(n_inter)]
    for j in range(n_inter):
        for k in range(1, r + 1):
            if rng.random() < p:
                cubre[j].add(k)
    if n_inter > 0:
        cubiertas = set().union(*cubre)
        for k in range(1, r + 1):
            if k not in cubiertas:
                cubre[rng.randrange(n_inter)].add(k)

    caso = {
        "id": caso_id,
        "descripcion": f"sintético: n={n}, B={B}, interacciones={n_inter}, r={r}, semilla={semilla}",
        "aceleracion": {"presupuesto": B, "etapas": etapas},
        "auditoria": {"categorias": r, "interacciones": [sorted(s) for s in cubre]},
    }
    variantes = random.Random(semilla * 7919 + 1)   # generador aparte para las variantes
    if flujo != "cadena":
        caso["aceleracion"]["aristas"] = generar_dag(n, semilla, flujo, grado)
        caso["descripcion"] += f", flujo={flujo}"
    if costos_auditoria:
        caso["auditoria"]["interacciones"] = [
            {"id": f"I{j + 1}", "cubre": sorted(s), "costo": variantes.randint(1, cmax_aud)}
            for j, s in enumerate(cubre)]
    if importancias:
        caso["auditoria"]["importancias"] = [variantes.randint(1, wmax) for _ in range(r)]
    if presupuesto_conjunto is not None:
        caso["presupuesto_conjunto"] = presupuesto_conjunto
    return caso


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description="Genera un caso sintético reproducible.")
    a.add_argument("--id", required=True)
    a.add_argument("--n", type=int, required=True, help="número de etapas")
    a.add_argument("--B", type=int, required=True, help="presupuesto")
    a.add_argument("--interacciones", type=int, required=True)
    a.add_argument("--categorias", type=int, required=True)
    a.add_argument("--semilla", type=int, required=True)
    a.add_argument("--p", type=float, default=0.25, help="probabilidad de cobertura")
    a.add_argument("--flujo", choices=FLUJOS, default="cadena", help="forma del flujo (variante 3)")
    a.add_argument("--grado", type=int, default=2, help="máximo de predecesores en el flujo general")
    a.add_argument("--costos-auditoria", action="store_true", help="costos de auditoría (variante 1)")
    a.add_argument("--importancias", action="store_true", help="importancias de categorías (variante 1)")
    a.add_argument("--presupuesto-conjunto", type=int, default=None, help="presupuesto conjunto (variante 2)")
    a.add_argument("--salida", default="casos")
    args = a.parse_args(argv)
    caso = generar_caso(args.id, args.n, args.B, args.interacciones, args.categorias,
                        args.semilla, p=args.p, flujo=args.flujo, grado=args.grado,
                        costos_auditoria=args.costos_auditoria, importancias=args.importancias,
                        presupuesto_conjunto=args.presupuesto_conjunto)
    destino = Path(args.salida)
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / f"{args.id}.json"
    ruta.write_text(json.dumps(caso, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Caso escrito en {ruta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
