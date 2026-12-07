"""Pruebas de las variantes (segunda entrega). Ejecutar con:  python -m pytest -q"""

import random
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import pytest

from ruta import aceleracion, auditoria, conjunto, ejecutar, grafo
from ruta.generador import generar_caso, generar_dag
from ruta.io_casos import ErrorDeFormato, cargar_caso, caso_desde_dict
from ruta.modelos import Etapa, InstanciaAceleracion, InstanciaAuditoria

VARIANTES = Path(__file__).resolve().parent.parent / "casos_variantes"


def _subconjuntos(n):
    for k in range(n + 1):
        yield from combinations(range(n), k)


def _ruta_mas_larga_recursiva(inst, aceleradas=frozenset()):
    """Referencia independiente: longitud de la ruta más larga por recursión con memoria."""
    pred = {v: [] for v in range(inst.n)}
    for u, v in inst.aristas_efectivas():
        pred[v].append(u)
    dur = grafo.duraciones(inst, aceleradas)

    @lru_cache(maxsize=None)
    def fin(v):
        return dur[v] + max((fin(u) for u in pred[v]), default=0)

    return max((fin(v) for v in range(inst.n)), default=0)


def _optimo_dag(inst):
    """Referencia independiente: menor ruta crítica revisando todos los subconjuntos."""
    return min(_ruta_mas_larga_recursiva(inst, frozenset(A)) for A in _subconjuntos(inst.n)
               if sum(inst.etapas[i].c for i in A) <= inst.presupuesto)


# ------------------------------------------------------------ Casos de prueba del monitor

def test_variante_1_auditoria_ponderada():
    caso = cargar_caso(VARIANTES / "variante_1.json")
    assert caso.variante == "auditoria_ponderada"
    assert ejecutar.partes_a_ejecutar(caso) == ["auditoria", "auditoria_ponderada"]
    inst = caso.auditoria_ponderada
    voraz = auditoria.voraz_ponderado(inst)
    assert voraz.seleccion == ["E03", "E01", "E05", "E09"] and voraz.costo == 14
    opt = auditoria.exacta_ponderada_por_categorias(inst)
    assert [inst.nombres_interacciones[j] for j in opt] == ["E01", "E05", "E06"]
    assert auditoria.costo_de(inst, opt) == 13
    assert auditoria.costo_de(inst, auditoria.exacta_ponderada(inst)) == 13
    assert voraz.costo <= voraz.cota_H * 13


def test_variante_2_presupuesto_conjunto():
    caso = cargar_caso(VARIANTES / "variante_2.json")
    assert caso.aceleracion is None and caso.presupuesto_conjunto == 30   # no trae presupuesto_aceleracion_B
    assert ejecutar.partes_a_ejecutar(caso) == ["presupuesto_conjunto"]
    aud = caso.auditoria_ponderada
    ex = conjunto.exacto(caso.flujo, aud, 30)
    ap = conjunto.aproximado(caso.flujo, aud, 30)
    assert ex.auditadas == ["E01", "E02"] and ex.costo_auditoria == 7
    assert ex.presupuesto_aceleracion == 23 and ex.duracion_minima == 89
    assert ap.auditadas == ["E03", "E01", "E02"] and ap.costo_auditoria == 10
    assert ap.presupuesto_aceleracion == 20 and ap.duracion_minima == 93
    assert ex.costo_auditoria + ex.costo_aceleracion <= 30
    assert ap.costo_auditoria + ap.costo_aceleracion <= 30


def test_variante_3_paralelo_sin_cruce():
    caso = cargar_caso(VARIANTES / "variante_3.json")
    inst = caso.aceleracion
    assert not inst.es_cadena and inst.n == 10 and inst.m == 11
    assert ejecutar.partes_a_ejecutar(caso) == ["aceleracion_dag"]
    base = grafo.ruta_mas_larga(inst)
    assert base.duracion == 69
    assert [inst.etapas[v].nombre for v in base.ruta_critica] == ["E01", "E02", "E03", "E04", "E10"]
    sp = grafo.exacta_serie_paralelo(inst)
    assert sp is not None and sp.duracion == 48 and sp.costo <= 20
    assert [inst.etapas[v].nombre for v in sp.aceleradas] == ["E01", "E02", "E07", "E10"]
    assert grafo.exacta_fuerza_bruta(inst).duracion == 48
    res = grafo.resolver_dag(inst, registrar_traza=True)
    assert res.metodo_exacto == grafo.METODO_SERIE_PARALELO
    # el voraz elige por d/c nominal: en el paso 3 acelera E03, que no acorta nada (otra rama empata)
    assert res.voraz.duracion == 57 and res.voraz.costo == 17
    assert grafo.solucion_como_dict(inst, res.voraz)["etapas_aceleradas_id"] == ["E02", "E03", "E06", "E07"]
    assert [p["etapa"] for p in res.traza["voraz"]["elecciones"]] == ["E02", "E07", "E03", "E06"]
    assert all(res.traza["exacto"]["verificacion"].values())


def test_variante_4_paralelo_con_cruces():
    caso = cargar_caso(VARIANTES / "variante_4.json")
    inst = caso.aceleracion
    assert grafo.ruta_mas_larga(inst).duracion == 75
    assert grafo.exacta_serie_paralelo(inst) is None       # las aristas cruzan entre ramas
    opt, metodo = grafo.exacta(inst)
    assert metodo == grafo.METODO_FUERZA_BRUTA_DAG and opt.duracion == 49 and opt.costo <= 24
    assert _optimo_dag(inst) == 49
    voraz = grafo.voraz_ruta_critica(inst)
    assert voraz.duracion == 52 and voraz.costo == 24


def test_ejecucion_de_las_variantes(tmp_path):
    assert ejecutar.main([str(VARIANTES), "--salida", str(tmp_path), "--repeticiones", "1"]) == 0
    texto = (tmp_path / "variante_3_traza.txt").read_text(encoding="utf-8")
    assert "Ruta crítica: E01 -> E02 -> E03 -> E04 -> E10; duración = 69" in texto
    filas = (tmp_path / "resumen.csv").read_text(encoding="utf-8").splitlines()
    assert len(filas) == 1 + 5   # variante_1 tiene dos partes


# ------------------------------------------------------------ Variante 3: DAG

@pytest.mark.parametrize("semilla", range(40))
def test_ruta_mas_larga_igual_a_recursion(semilla):
    rng = random.Random(semilla)
    caso = caso_desde_dict(generar_caso("t", rng.randint(1, 25), 10, 1, 1, semilla,
                                        flujo=rng.choice(["serie_paralelo", "general"])))
    inst = caso.aceleracion
    A = frozenset(i for i in range(inst.n) if rng.random() < 0.3)
    res = grafo.ruta_mas_larga(inst, A)
    assert res.duracion == _ruta_mas_larga_recursiva(inst, A)
    # la ruta crítica es un camino del DAG cuya duración es la ruta más larga
    aristas = set(inst.aristas_efectivas())
    assert all((u, v) in aristas for u, v in zip(res.ruta_critica, res.ruta_critica[1:]))
    dur = grafo.duraciones(inst, A)
    assert sum(dur[v] for v in res.ruta_critica) == res.duracion
    assert all(h >= -1e-9 for h in res.holgura) and set(res.ruta_critica) <= set(res.criticas)


@pytest.mark.parametrize("semilla", range(40))
def test_serie_paralelo_igual_a_fuerza_bruta(semilla):
    rng = random.Random(500 + semilla)
    n = rng.randint(1, 11)
    caso = caso_desde_dict(generar_caso("t", n, rng.randint(0, 30), 1, 1, semilla, flujo="serie_paralelo"))
    inst = caso.aceleracion
    sp = grafo.exacta_serie_paralelo(inst)
    assert sp is not None, "el generador serie-paralelo debe dar flujos reducibles"
    assert sp.duracion == _optimo_dag(inst) == grafo.exacta_fuerza_bruta(inst).duracion
    assert sp.costo <= inst.presupuesto
    assert _ruta_mas_larga_recursiva(inst, frozenset(sp.aceleradas)) == sp.duracion


@pytest.mark.parametrize("semilla", range(40))
def test_fuerza_bruta_y_voraz_en_dag_general(semilla):
    rng = random.Random(900 + semilla)
    caso = caso_desde_dict(generar_caso("t", rng.randint(1, 9), rng.randint(0, 30), 1, 1, semilla,
                                        flujo="general", grado=3))
    inst = caso.aceleracion
    opt = grafo.exacta_fuerza_bruta(inst)
    assert opt.duracion == _optimo_dag(inst) and opt.costo <= inst.presupuesto
    voraz = grafo.voraz_ruta_critica(inst)
    assert voraz.costo <= inst.presupuesto
    assert opt.duracion <= voraz.duracion <= grafo.ruta_mas_larga(inst).duracion
    assert _ruta_mas_larga_recursiva(inst, frozenset(voraz.aceleradas)) == voraz.duracion


@pytest.mark.parametrize("semilla", range(20))
def test_dag_en_cadena_igual_a_mochila(semilla):
    caso = caso_desde_dict(generar_caso("t", random.Random(semilla).randint(1, 12), 25, 1, 1, semilla))
    cadena = caso.aceleracion
    como_dag = InstanciaAceleracion(cadena.etapas, cadena.presupuesto, aristas=cadena.aristas_efectivas())
    mochila = aceleracion.resolver(cadena)
    assert grafo.ruta_mas_larga(como_dag).duracion == cadena.duracion_normal
    assert grafo.exacta_serie_paralelo(como_dag).duracion == mochila.duracion_minima
    assert grafo.exacta_serie_paralelo(cadena).duracion == mochila.duracion_minima


def test_podar_quita_aceleraciones_inutiles():
    # dos ramas paralelas: acelerar la corta no sirve
    inst = InstanciaAceleracion([Etapa(10, 1, 5), Etapa(3, 1, 2)], presupuesto=2, aristas=[])
    assert grafo.podar(inst, [0, 1]) == [0]
    assert grafo.exacta_serie_paralelo(inst).aceleradas == [0]


def test_flujo_con_ciclo():
    with pytest.raises(grafo.FlujoConCiclo):
        grafo.orden_topologico(3, [(0, 1), (1, 2), (2, 0)])
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict({"aceleracion": {"presupuesto": 1, "etapas": [[1, 1, 1], [1, 1, 1]],
                                         "aristas": [[1, 2], [2, 1]]}})


def test_generar_dag_es_aciclico():
    for tipo in ("serie_paralelo", "general"):
        for semilla in range(10):
            aristas = generar_dag(30, semilla, tipo)
            grafo.orden_topologico(30, [(u - 1, v - 1) for u, v in aristas])
            assert all(u < v for u, v in aristas) or tipo == "serie_paralelo"


# ------------------------------------------------------------ Variante 1: cobertura ponderada

def _inst_pond(semilla, n_max=9, r_max=8):
    rng = random.Random(2000 + semilla)
    caso = caso_desde_dict(generar_caso("t", 1, 1, rng.randint(1, n_max), rng.randint(0, r_max), semilla,
                                        p=rng.choice([0.2, 0.4]), costos_auditoria=True,
                                        importancias=rng.random() < 0.5, cmax_aud=rng.choice([1, 3, 10])))
    return caso.auditoria_ponderada or caso.auditoria


def _costo_minimo(inst):
    universo = frozenset(range(inst.r))
    return min(sum(inst.costos[j] for j in S) for S in _subconjuntos(inst.n)
               if frozenset().union(*(inst.interacciones[j] for j in S)) == universo)


@pytest.mark.parametrize("semilla", range(40))
def test_exactos_ponderados_iguales_a_referencia(semilla):
    inst = _inst_pond(semilla)
    ref = _costo_minimo(inst)
    por_cat = auditoria.exacta_ponderada_por_categorias(inst)
    fb = auditoria.exacta_ponderada(inst)
    assert auditoria.cubre_todo(inst, por_cat) and auditoria.cubre_todo(inst, fb)
    assert auditoria.costo_de(inst, por_cat) == auditoria.costo_de(inst, fb) == ref


@pytest.mark.parametrize("semilla", range(40))
def test_voraz_ponderado_respeta_cota_adaptada(semilla):
    inst = _inst_pond(semilla)
    res = auditoria.voraz_ponderado(inst, registrar_traza=True)
    assert res.traza["verificacion"]["cubre_todas_las_categorias"]
    opt = _costo_minimo(inst)
    assert opt <= res.costo <= auditoria.armonico(inst.d_ponderado) * opt + 1e-9
    assert auditoria.armonico(inst.d_ponderado) <= auditoria.armonico(inst.importancia_total)


@pytest.mark.parametrize("semilla", range(20))
def test_voraz_ponderado_sin_pesos_es_el_voraz_base(semilla):
    caso = caso_desde_dict(generar_caso("t", 1, 1, 8, 10, semilla))
    inst = caso.auditoria
    assert not inst.ponderada
    assert auditoria.voraz_ponderado(inst).seleccion == auditoria.voraz(inst).seleccion


def test_importancia_cambia_la_eleccion():
    # sin importancias empatan; con importancia 5 en la categoría 2 gana la interacción 2
    base = InstanciaAuditoria(["a", "b"], [frozenset({0}), frozenset({1})], costos=[1, 1])
    assert auditoria.voraz_ponderado(base).seleccion[0] == "1"
    pesada = InstanciaAuditoria(["a", "b"], [frozenset({0}), frozenset({1})], costos=[1, 1], importancias=[1, 5])
    res = auditoria.voraz_ponderado(pesada)
    assert res.seleccion[0] == "2" and res.cota_H == auditoria.armonico(5)


# ------------------------------------------------------------ Variante 2: presupuesto conjunto

def _referencia_conjunta(flujo, aud, B):
    """Menor duración revisando todas las parejas (auditoría que cubre, aceleración)."""
    universo = frozenset(range(aud.r))
    mejor = None
    for S in _subconjuntos(aud.n):
        if frozenset().union(*(aud.interacciones[j] for j in S)) != universo:
            continue
        resto = B - sum(aud.costos[j] for j in S)
        if resto < 0:
            continue
        for A in _subconjuntos(flujo.n):
            if sum(flujo.etapas[i].c for i in A) <= resto:
                L = _ruta_mas_larga_recursiva(flujo, frozenset(A))
                mejor = L if mejor is None else min(mejor, L)
    return mejor


@pytest.mark.parametrize("semilla", range(40))
def test_conjunto_exacto_igual_a_referencia(semilla):
    rng = random.Random(3000 + semilla)
    caso = caso_desde_dict(generar_caso("t", rng.randint(1, 6), 0, rng.randint(1, 5), rng.randint(1, 5),
                                        semilla, p=0.4, costos_auditoria=True, cmax_aud=6,
                                        flujo=rng.choice(["cadena", "serie_paralelo", "general"]),
                                        presupuesto_conjunto=rng.randint(0, 40)))
    aud = caso.auditoria_ponderada or caso.auditoria
    B = caso.presupuesto_conjunto
    ref = _referencia_conjunta(caso.flujo, aud, B)
    ex = conjunto.exacto(caso.flujo, aud, B)
    ap = conjunto.aproximado(caso.flujo, aud, B)
    if ref is None:
        assert not ex.factible
    else:
        assert ex.factible and ex.duracion_minima == ref
        assert ex.costo_auditoria + ex.costo_aceleracion <= B
        if ap.factible:
            assert ap.duracion_minima >= ex.duracion_minima
            assert ap.costo_auditoria >= ex.costo_auditoria


def test_conjunto_infactible():
    caso = caso_desde_dict({"presupuesto_conjunto": 2,
                            "aceleracion": {"etapas": [[5, 1, 2]]},
                            "auditoria": {"categorias": 1, "interacciones": [{"cubre": [1], "costo": 3}]}})
    assert caso.aceleracion is None and caso.flujo.n == 1
    plan = conjunto.exacto(caso.flujo, caso.auditoria_ponderada, 2)
    assert not plan.factible and plan.como_dict(2)["factible"] is False


# ------------------------------------------------------------ Lectura de las variantes

def test_formato_propio_con_variantes():
    caso = caso_desde_dict({
        "presupuesto_conjunto": 9,
        "aceleracion": {"presupuesto": 4, "etapas": [{"t": 5, "c": 2, "d": 3, "nombre": "A"},
                                                     {"t": 4, "c": 1, "d": 1, "nombre": "B"},
                                                     {"t": 6, "c": 2, "d": 2, "nombre": "C"}],
                        "aristas": [["A", "B"], [1, 3]]},
        "auditoria": {"categorias": ["x", "y"], "importancias": [2, 1],
                      "interacciones": [{"id": "I1", "cubre": ["x"], "costo": 2}, {"id": "I2", "cubre": ["y"]}]},
    })
    assert caso.aceleracion.aristas == [(0, 1), (0, 2)]
    assert caso.auditoria_ponderada.costos == [2, 1] and caso.auditoria_ponderada.importancias == [2, 1]
    assert caso.auditoria.costos == [1, 1]   # la instancia base no usa costos
    assert ejecutar.partes_a_ejecutar(caso) == ["aceleracion_dag", "auditoria", "auditoria_ponderada",
                                                "presupuesto_conjunto"]


@pytest.mark.parametrize("datos", [
    {"auditoria": {"categorias": 2, "importancias": [1, 0], "interacciones": [[1, 2]]}},   # importancia 0
    {"auditoria": {"categorias": 2, "importancias": [1], "interacciones": [[1, 2]]}},      # faltan importancias
    {"auditoria": {"categorias": 1, "interacciones": [{"cubre": [1], "costo": -1}]}},      # costo negativo
    {"aceleracion": {"etapas": [[1, 1, 1]]}},                                            # sin presupuesto
    {"presupuesto_conjunto": 3, "aceleracion": {"etapas": [[1, 1, 1]]}},                 # conjunto sin auditoría
    {"aceleracion": {"presupuesto": 1, "etapas": [[1, 1, 1]], "aristas": [[1, 1]]}},     # bucle
    {"aceleracion": {"presupuesto": 1, "etapas": [[1, 1, 1]], "aristas": [[1, 2]]}},     # etapa fuera de rango
])
def test_errores_de_formato_variantes(datos):
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


def test_docente_variaciones_parciales_son_candidatas():
    datos = {
        "parametros": {"presupuesto_conjunto_aceleracion_y_auditoria": 10},
        "flujo": [{"origen": "A", "destino": "B"}],
        "categorias_riesgo": [{"id": "R1", "importancia": 3}, {"id": "R2"}],
        "etapas": [
            {"id": "A", "duracion_normal": 5, "costo_aceleracion": 2, "reduccion_tiempo_si_acelera": 3,
             "riesgos_cubiertos_auditoria_completa": ["R1", "R2"],
             "variaciones_auditoria": [{"id": "parcial", "costo": 2, "riesgos_cubiertos": ["R1"]},
                                       {"id": "completa", "costo": 6, "riesgos_cubiertos": ["R1", "R2"]}]},
            {"id": "B", "duracion_normal": 4, "costo_aceleracion": 3, "reduccion_tiempo_si_acelera": 1,
             "costo_auditoria": 1, "riesgos_cubiertos_auditoria_completa": ["R2"]},
        ],
    }
    caso = caso_desde_dict(datos)
    pond = caso.auditoria_ponderada
    # la completa de A toma el costo de su variación "completa"; la parcial es otra candidata
    assert pond.nombres_interacciones == ["A", "A:parcial", "B"] and pond.costos == [6, 2, 1]
    assert pond.importancias == [3, 1]
    opt = auditoria.exacta_ponderada_por_categorias(pond)
    assert [pond.nombres_interacciones[j] for j in opt] == ["A:parcial", "B"]


# ------------------------------------------------------------ Experimentos

def test_experimentos_rapidos(tmp_path):
    from ruta import experimentos
    assert experimentos.main(["--rapido", "--salida", str(tmp_path), "--semillas", "1",
                              "--repeticiones", "1"]) == 0
    filas = (tmp_path / "tiempos.csv").read_text(encoding="utf-8").splitlines()
    assert len(filas) == 1 + 5 * len(experimentos.EXPERIMENTOS)   # al menos 5 tamaños por experimento
    assert "memoria_pico_bytes" in filas[0] and "M_teorica" in filas[0]
    assert {"mochila_B", "serie_paralelo_B"} <= {e.nombre for e in experimentos.EXPERIMENTOS}
    assert all(len(e.tamanos) >= 5 and e.tamanos == sorted(e.tamanos) for e in experimentos.EXPERIMENTOS)
    for nombre in ("perdida_conjunto", "calidad_ponderada", "calidad_dag"):
        assert (tmp_path / f"{nombre}.csv").exists()


def test_calidad_contra_el_exacto():
    from ruta import experimentos
    filas = experimentos.analisis_calidad_ponderada(rapido=True, semillas=10)
    assert len(filas) == 5 and all(f["cumple_la_cota"] and f["razon_maxima"] >= 1 for f in filas)
    filas = experimentos.analisis_calidad_dag(rapido=True, semillas=10)
    assert len(filas) == 10 and all(f["razon_media_heuristica_sobre_optimo"] >= 1 for f in filas)


# ------------------------------------------------------------ Casos borde (aportes de la rama feat/variantes)

def test_todas_las_rutas_criticas_variante_3():
    inst = cargar_caso(VARIANTES / "variante_3.json").aceleracion
    nombres = lambda rutas: [[inst.etapas[v].nombre for v in r] for r in rutas]   # noqa: E731
    rutas, total = grafo.rutas_criticas(inst)
    assert total == 1 and nombres(rutas) == [["E01", "E02", "E03", "E04", "E10"]]
    # después del óptimo quedan dos rutas empatadas
    opt = grafo.exacta_serie_paralelo(inst)
    rutas, total = grafo.rutas_criticas(inst, set(opt.aceleradas))
    assert total == 2 and nombres(rutas) == [["E01", "E02", "E03", "E04", "E10"],
                                             ["E01", "E05", "E06", "E07", "E10"]]


def test_rutas_criticas_cuenta_sin_listar_todas():
    # k rombos en serie: 2^k rutas críticas empatadas; se cuentan todas y se listan a lo sumo `maximo`
    k, aristas, etapas = 12, [], [Etapa(1, 1, 0)]
    for i in range(k):
        a, b, c = len(etapas), len(etapas) + 1, len(etapas) + 2
        etapas += [Etapa(1, 1, 0), Etapa(1, 1, 0), Etapa(1, 1, 0)]
        aristas += [(a - 1, a), (a - 1, b), (a, c), (b, c)]
    inst = InstanciaAceleracion(etapas, 0, aristas=aristas)
    rutas, total = grafo.rutas_criticas(inst, maximo=5)
    assert total == 2 ** k and len(rutas) == 5
    assert all(sum(grafo.duraciones(inst, set())[v] for v in r) == grafo.ruta_mas_larga(inst).duracion
               for r in rutas)


def test_empate_de_rutas_con_duraciones_decimales():
    # 0.1 + 0.2 no es exactamente 0.3 en punto flotante; el empate se detecta con tolerancia
    inst = InstanciaAceleracion([Etapa(0.1, 1, 0), Etapa(0.2, 1, 0), Etapa(0.3, 1, 0)], 0,
                                aristas=[(0, 1)])
    _, total = grafo.rutas_criticas(inst)
    assert total == 2 and len(grafo.ruta_mas_larga(inst).criticas) == 3


def test_reduccion_cero_y_presupuesto_cero():
    inst = InstanciaAceleracion([Etapa(5, 1, 0), Etapa(4, 1, 2)], presupuesto=10, aristas=[(0, 1)])
    for sol in (grafo.exacta_serie_paralelo(inst), grafo.exacta_fuerza_bruta(inst), grafo.voraz_ruta_critica(inst)):
        assert sol.aceleradas == [1] and sol.duracion == 7   # acelerar la etapa con d = 0 no sirve
    sin = inst.con_presupuesto(0)
    for sol in (grafo.exacta_serie_paralelo(sin), grafo.exacta_fuerza_bruta(sin), grafo.voraz_ruta_critica(sin)):
        assert sol.aceleradas == [] and sol.costo == 0 and sol.duracion == 9


@pytest.mark.parametrize("costo", [-1, 2.5, "3", True, None])
def test_docente_rechaza_costos_de_auditoria_invalidos(costo):
    datos = {
        "parametros": {"presupuesto_aceleracion_B": 1},
        "flujo": [],
        "categorias_riesgo": [{"id": "R1"}],
        "etapas": [{"id": "A", "duracion_normal": 5, "costo_aceleracion": 2, "reduccion_tiempo_si_acelera": 1,
                    "costo_auditoria": costo, "riesgos_cubiertos_auditoria_completa": ["R1"]}],
    }
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


def test_v2_permite_auditar_y_acelerar_la_misma_etapa():
    caso = cargar_caso(VARIANTES / "variante_2.json")
    aud = caso.auditoria_ponderada
    plan = conjunto.exacto(caso.flujo, aud, 30)
    filas = conjunto.decisiones_por_etapa(caso.flujo, aud, plan)
    ambas = [f["etapa"] for f in filas if f["auditar"] and f["acelerar"]]
    assert ambas == ["E01", "E02"]
    assert sum(f["costo_auditoria"] + f["costo_aceleracion"] for f in filas) == 30
    assert sorted(r for f in filas for r in f["riesgos_nuevos"]) == aud.categorias


@pytest.mark.parametrize("semilla", range(30))
def test_verificacion_por_enumeracion_coincide_con_el_exacto(semilla):
    rng = random.Random(4000 + semilla)
    caso = caso_desde_dict(generar_caso("t", rng.randint(1, 7), 0, rng.randint(1, 6), rng.randint(1, 5),
                                        semilla, p=0.4, costos_auditoria=True, cmax_aud=6,
                                        flujo=rng.choice(["cadena", "serie_paralelo", "general"]),
                                        presupuesto_conjunto=rng.randint(0, 40)))
    aud = caso.auditoria_ponderada or caso.auditoria
    ex = conjunto.exacto(caso.flujo, aud, caso.presupuesto_conjunto)
    ver = conjunto.verificar_por_enumeracion(caso.flujo, aud, caso.presupuesto_conjunto)
    assert ver["factible"] == ex.factible
    if ex.factible:
        assert ver["duracion_optima"] == ex.duracion_minima
    assert conjunto.decisiones_por_etapa(caso.flujo, aud, ex) is None   # formato propio: sin etapas por candidata


def test_trazas_muestran_rutas_y_verificacion(tmp_path):
    assert ejecutar.main([str(VARIANTES), "--salida", str(tmp_path), "--repeticiones", "1"]) == 0
    v3 = (tmp_path / "variante_3_traza.txt").read_text(encoding="utf-8")
    assert "Rutas críticas después: 2" in v3 and "E01 -> E05 -> E06 -> E07 -> E10" in v3
    v2 = (tmp_path / "variante_2_traza.txt").read_text(encoding="utf-8")
    assert "Hipótesis: auditar y acelerar" in v2 and "coincide con el exacto: True" in v2


# ------------------------------------------------------------ Casos de control de la guía (segunda entrega)

CONTROL = Path(__file__).resolve().parent.parent / "casos_control"


def _ids_dag(inst, sol):
    return grafo.solucion_como_dict(inst, sol)["etapas_aceleradas_id"]


def test_control_tabla_4_1():
    # Segunda_Entrega_2026B.pdf, Tabla 4.1: A -> B, A -> C, B -> C, C -> D con B = 4
    inst = cargar_caso(CONTROL / "control_v3_tabla_4_1.json").aceleracion
    assert not inst.es_cadena and inst.presupuesto == 4
    assert grafo.ruta_mas_larga(inst).duracion == 39
    res = grafo.resolver_dag(inst, registrar_traza=True)
    assert _ids_dag(inst, res.voraz) == ["B"] and res.voraz.duracion == 35
    assert _ids_dag(inst, res.exacto) == ["C"] and res.exacto.duracion == 28
    fb = grafo.exacta_fuerza_bruta(inst)
    assert _ids_dag(inst, fb) == ["C"] and fb.duracion == 28 and _optimo_dag(inst) == 28


@pytest.mark.parametrize(("regla", "etapas", "duracion"), [
    (0, ["B"], 35),
    (1, ["C"], 28),
    (2, ["C"], 28),
    (3, ["C"], 28),
])
def test_reglas_sustentacion_control_tabla_4_1(regla, etapas, duracion):
    inst = cargar_caso(CONTROL / "control_v3_tabla_4_1.json").aceleracion
    sol = grafo.voraz_ruta_critica(inst, registrar_traza=True, regla=regla)
    assert _ids_dag(inst, sol) == etapas
    assert sol.duracion == duracion
    assert sol.costo <= inst.presupuesto
    assert len(sol.aceleradas) == len(set(sol.aceleradas))
    assert sol.duracion == grafo.ruta_mas_larga(inst, set(sol.aceleradas)).duracion
    assert sol.traza
    if regla == 1:
        assert sol.traza["intercambios_aceptados"] == [
            {"quitar": "B", "agregar": "C", "duracion_despues": 28, "presupuesto_restante": 0}
        ]
    if regla == 2:
        assert len(sol.traza["planes_finales"]) <= 2
        assert sol.traza["plan_elegido"] == ["C"]
    if regla == 3:
        assert sol.traza["grupo_elegido"] == 2


def test_regla_3_mitad_sin_candidatos_conserva_dag_completo():
    inst = InstanciaAceleracion(
        [Etapa(10, 5, 2, "A"), Etapa(5, 1, 4, "B")],
        presupuesto=1,
        aristas=[(0, 1)],
    )
    sol = grafo.voraz_ruta_critica(inst, registrar_traza=True, regla=3)
    assert sol.aceleradas == [1]
    assert sol.costo == 1
    assert sol.duracion == 11
    assert sol.duracion == grafo.ruta_mas_larga(inst, set(sol.aceleradas)).duracion
    assert sol.traza["grupos"][0]["etapas_aceleradas"] == []
    assert sol.traza["grupos"][1]["etapas_aceleradas"] == ["B"]


@pytest.mark.parametrize(("regla", "etapas", "duracion"), [
    (0, ["B"], 35),
    (1, ["C"], 28),
    (2, ["C"], 28),
    (3, ["C"], 28),
])
def test_cli_selecciona_regla_paralelo(tmp_path, regla, etapas, duracion):
    import json

    salida = tmp_path / f"regla_{regla}"
    assert ejecutar.main([
        str(CONTROL / "control_v3_tabla_4_1.json"),
        "--salida", str(salida),
        "--repeticiones", "1",
        "--regla-paralelo", str(regla),
    ]) == 0
    datos = json.loads((salida / "control_v3_tabla_4_1.json").read_text(encoding="utf-8"))
    dag = datos["aceleracion_dag"]
    assert dag["regla_paralelo"] == regla
    assert dag["resultado"]["voraz"]["etapas_aceleradas_id"] == etapas
    assert dag["resultado"]["voraz"]["duracion_minima"] == duracion
    assert dag["resultado"]["exacto"]["etapas_aceleradas_id"] == ["C"]
    assert dag["resultado"]["exacto"]["duracion_minima"] == 28


def test_control_tabla_4_1_sobre_cadena(tmp_path):
    caso = cargar_caso(CONTROL / "control_v3_cadena.json")
    assert caso.aceleracion.es_cadena
    assert ejecutar.partes_a_ejecutar(caso) == ["aceleracion", "aceleracion_dag"]
    mochila = aceleracion.resolver(caso.aceleracion)
    assert mochila.ids_etapas_aceleradas == ["C"] and mochila.duracion_minima == 28
    assert grafo.ruta_mas_larga(caso.aceleracion).duracion == caso.aceleracion.duracion_normal == 39
    assert ejecutar.main([str(CONTROL), "--salida", str(tmp_path), "--repeticiones", "1"]) == 0
    texto = (tmp_path / "control_v3_cadena_traza.txt").read_text(encoding="utf-8")
    assert "suma de duraciones = 39; coincide: True" in texto
    assert "coincide el subconjunto: True, coincide la duración: True" in texto
    texto = (tmp_path / "control_v3_tabla_4_1_traza.txt").read_text(encoding="utf-8")
    assert "Voraz sobre la ruta crítica: acelerar ['B'], costo 1; duración = 35" in texto
    assert "acelerar ['C'], duración 28; coincide con el exacto: True" in texto


def test_control_tablas_4_2_y_4_3(tmp_path):
    # Equipos de tres: el grafo con cruces, B = 7
    caso = cargar_caso(CONTROL / "control_v4_tabla_4_3.json")
    inst = caso.aceleracion
    nombres = lambda r: [inst.etapas[v].nombre for v in r]   # noqa: E731
    assert grafo.exacta_serie_paralelo(inst) is None and grafo.ruta_mas_larga(inst).duracion == 25
    res = grafo.resolver_dag(inst, registrar_traza=True)
    assert _ids_dag(inst, res.voraz) == ["B", "F"] and res.voraz.duracion == 22
    assert res.traza["voraz"]["ruta_critica_final"] == ["A", "C", "E", "F"]
    assert res.metodo_exacto == grafo.METODO_FUERZA_BRUTA_DAG
    assert _ids_dag(inst, res.exacto) == ["A", "E", "F"] and res.exacto.costo == 7 and res.exacto.duracion == 15
    assert res.traza["exacto"]["ruta_critica_despues"] == ["A", "B", "E", "F"]
    assert _optimo_dag(inst) == 15
    # longitudes de las cuatro rutas (Tabla 4.3)
    por_nombre = {e.nombre: i for i, e in enumerate(inst.etapas)}
    def largo(ruta, acel):
        return sum(inst.etapas[por_nombre[x]].t - (inst.etapas[por_nombre[x]].d if x in acel else 0) for x in ruta)
    rutas = ["ABDF", "ABEF", "ACEF", "ACDF"]
    assert [largo(r, "") for r in rutas] == [19, 25, 25, 19]
    assert [largo(r, "BF") for r in rutas] == [9, 15, 22, 16]
    assert [largo(r, "AEF") for r in rutas] == [14, 15, 15, 14]
    assert nombres(grafo.ruta_critica_lexicografica(inst)) == ["A", "B", "E", "F"]
    # la mochila sobre A -> C -> E -> F da 14 como cadena, pero el flujo completo mide 20
    salida = ejecutar._mochila_por_rama(inst)
    acef = next(f for f in salida if f["ruta"] == ["A", "C", "E", "F"])
    assert acef["duracion_como_cadena"] == 14 and acef["duracion_del_flujo_completo"] == 20
    assert {"aceleradas": ["A", "C", "F"], "costo": 6, "duracion_del_flujo_completo": 20} in         acef["subconjuntos_optimos_empatados"]


def test_variante_1_traza_con_costo_acumulado_y_enumeracion(tmp_path):
    assert ejecutar.main([str(VARIANTES / "variante_1.json"), "--salida", str(tmp_path),
                          "--repeticiones", "1"]) == 0
    import json
    datos = json.loads((tmp_path / "variante_1.json").read_text(encoding="utf-8"))
    pasos = datos["auditoria_ponderada"]["traza"]["elecciones"]
    assert [p["costo_acumulado"] for p in pasos] == [3, 7, 9, 14]
    en = datos["auditoria_ponderada"]["verificacion_exacta"]["enumeracion"]
    assert en["costo_optimo"] == 13 and en["coincide_el_costo"]


def test_desempates_de_la_heuristica():
    # una sola ruta X -> Y -> Z; Y y Z empatan en d/c = 2: gana la de mayor d (Z)
    inst = InstanciaAceleracion([Etapa(5, 9, 1, "X"), Etapa(5, 1, 2, "Y"), Etapa(9, 2, 4, "Z")], 2,
                                aristas=[(0, 1), (1, 2)])
    assert grafo.voraz_ruta_critica(inst).aceleradas == [2]
    # mismo d/c y mismo d: gana el menor índice (por nombre, aunque el orden interno sea otro)
    inst = InstanciaAceleracion([Etapa(5, 1, 2, "E02"), Etapa(5, 1, 2, "E01")], 1, aristas=[(1, 0)])
    assert grafo.voraz_ruta_critica(inst).aceleradas == [1]
    # c = 0 es razón infinita
    inst = InstanciaAceleracion([Etapa(5, 1, 4, "A"), Etapa(5, 0, 1, "B")], 1, aristas=[(0, 1)])
    assert grafo.voraz_ruta_critica(inst).aceleradas == [0, 1]


def test_ruta_lexicografica_entre_empatadas():
    # A -> {B, C} -> D con B y C empatadas: la ruta lexicográficamente menor pasa por B
    inst = InstanciaAceleracion([Etapa(1, 1, 0, "A"), Etapa(3, 1, 0, "C"), Etapa(3, 1, 0, "B"),
                                 Etapa(1, 1, 0, "D")], 0, aristas=[(0, 1), (0, 2), (1, 3), (2, 3)])
    assert [inst.etapas[v].nombre for v in grafo.ruta_critica_lexicografica(inst)] == ["A", "B", "D"]


@pytest.mark.parametrize("semilla", range(40))
def test_ruta_lexicografica_igual_a_enumeracion(semilla):
    rng = random.Random(1300 + semilla)
    caso = caso_desde_dict(generar_caso("t", rng.randint(1, 12), 10, 1, 1, semilla,
                                        flujo=rng.choice(["serie_paralelo", "general"])))
    inst = caso.aceleracion
    # duraciones enteras pequeñas para forzar empates
    inst = InstanciaAceleracion([Etapa(rng.randint(1, 3), e.c, 0, e.nombre) for e in inst.etapas], 0,
                                aristas=inst.aristas)
    rango = grafo.rangos(inst)
    rutas, total = grafo.rutas_criticas(inst, maximo=10 ** 6)
    assert len(rutas) == total
    esperada = min(rutas, key=lambda r: [rango[v] for v in r])
    assert grafo.ruta_critica_lexicografica(inst) == esperada


@pytest.mark.parametrize("semilla", range(30))
def test_voraz_sigue_la_regla_del_enunciado(semilla):
    """Referencia independiente: rutas por enumeración y elección por (d/c, d, -rango)."""
    from fractions import Fraction
    rng = random.Random(1700 + semilla)
    caso = caso_desde_dict(generar_caso("t", rng.randint(1, 9), rng.randint(0, 30), 1, 1, semilla,
                                        flujo=rng.choice(["serie_paralelo", "general"])))
    inst = caso.aceleracion
    rango = grafo.rangos(inst)
    A, restante = set(), inst.presupuesto
    while True:
        rutas, _ = grafo.rutas_criticas(inst, A, maximo=10 ** 6)
        ruta = min(rutas, key=lambda r: [rango[v] for v in r])
        cand = [v for v in ruta if v not in A and inst.etapas[v].c <= restante and inst.etapas[v].d > 0]
        if not cand:
            break
        clave = lambda v: (Fraction(inst.etapas[v].d) / inst.etapas[v].c if inst.etapas[v].c else   # noqa: E731
                           float("inf"), inst.etapas[v].d, -rango[v])
        v = max(cand, key=clave)
        A.add(v)
        restante -= inst.etapas[v].c
    voraz = grafo.voraz_ruta_critica(inst)
    assert set(voraz.aceleradas) == A
    assert voraz.duracion == _ruta_mas_larga_recursiva(inst, frozenset(A))


# ------------------------------------------------------------ Variante 2: última fila de la DP

@pytest.mark.parametrize("semilla", range(20))
def test_ultima_fila_igual_a_mochilas(semilla):
    caso = caso_desde_dict(generar_caso("t", random.Random(semilla).randint(1, 12), 25, 1, 1, semilla))
    inst = caso.aceleracion
    fila = aceleracion.ultima_fila(inst, 40)
    assert len(fila) == 41
    for b in range(41):
        assert fila[b] == aceleracion.resolver(inst.con_presupuesto(b)).reduccion


def test_variante_2_perdida_por_ultima_fila():
    caso = cargar_caso(VARIANTES / "variante_2.json")
    aud = caso.auditoria_ponderada
    pf = conjunto.perdida_por_ultima_fila(caso.flujo, aud, 30, 7, 10)
    assert pf["reduccion_exacta"] == 31 and pf["reduccion_voraz"] == 27 and pf["reduccion_perdida"] == 4
    assert pf["presupuesto_mochila_exacto"] == 23 and pf["presupuesto_mochila_voraz"] == 20
    assert pf["cota_usada"] == "H(d)" and pf["perdida_maxima_segun_cota"] >= pf["reduccion_perdida"]
