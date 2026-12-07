"""Pruebas de la solución base. Ejecutar con:  python -m pytest -q"""

import copy
import json
import random
from itertools import combinations
from pathlib import Path

import pytest

from ruta import aceleracion, auditoria, ejecutar
from ruta.generador import generar_caso
from ruta.io_casos import ErrorDeFormato, cargar_caso, caso_desde_dict
from ruta.modelos import Etapa, InstanciaAceleracion, InstanciaAuditoria


# ------------------------------------------------------------ Parte 1

def _fuerza_bruta_aceleracion(inst):
    mejor = 0
    for k in range(inst.n + 1):
        for A in combinations(range(inst.n), k):
            if sum(inst.etapas[i].c for i in A) <= inst.presupuesto:
                mejor = max(mejor, sum(inst.etapas[i].d for i in A))
    return mejor


def test_ejemplo_formalizacion():
    inst = InstanciaAceleracion(
        etapas=[Etapa(5, 3, 2), Etapa(8, 4, 5), Etapa(6, 2, 3), Etapa(4, 3, 1)], presupuesto=6)
    res = aceleracion.resolver(inst, registrar_traza=True)
    assert res.etapas_aceleradas == [2, 3]
    assert res.reduccion == 8 and res.duracion_minima == 15 and res.costo == 6
    assert res.traza["tabla_DP"][4] == [0, 0, 3, 3, 5, 5, 8]
    assert res.ultima_fila_dp == res.traza["ultima_fila_dp"]
    assert res.reduccion_maxima_ultima_fila == res.reduccion == 8


def test_ejemplo_reduccion_mochila():
    # mochila w=(3,4,2), v=(4,5,3), W=5, V=7 -> L = 12 - 7 = 5 (respuesta SÍ)
    inst = InstanciaAceleracion(etapas=[Etapa(4, 3, 4), Etapa(5, 4, 5), Etapa(3, 2, 3)], presupuesto=5)
    res = aceleracion.resolver(inst)
    assert res.duracion_minima == 5 and res.etapas_aceleradas == [1, 3]


@pytest.mark.parametrize("semilla", range(40))
def test_dp_igual_a_fuerza_bruta(semilla):
    rng = random.Random(semilla)
    n = rng.randint(0, 9)
    etapas = []
    for _ in range(n):
        t = rng.randint(0, 15)
        etapas.append(Etapa(t, rng.randint(1, 8), rng.randint(0, t)))
    inst = InstanciaAceleracion(etapas=etapas, presupuesto=rng.randint(0, 25))
    res = aceleracion.resolver(inst, registrar_traza=True)
    assert res.reduccion == _fuerza_bruta_aceleracion(inst)
    assert res.costo <= inst.presupuesto
    assert sum(inst.etapas[i - 1].d for i in res.etapas_aceleradas) == res.reduccion
    assert all(res.traza["verificacion"].values())


def test_presupuesto_efectivo_y_limite():
    inst = InstanciaAceleracion(etapas=[Etapa(5, 2, 1), Etapa(5, 3, 2)], presupuesto=10**12)
    res = aceleracion.resolver(inst)
    assert res.presupuesto_efectivo == 5 and res.etapas_aceleradas == [1, 2]
    grande = InstanciaAceleracion(etapas=[Etapa(1, 10**9, 1), Etapa(1, 10**9, 1)], presupuesto=10**9)
    with pytest.raises(aceleracion.PresupuestoDemasiadoGrande):
        aceleracion.resolver(grande)


# ------------------------------------------------------------ Parte 2

def _inst_aud(r, conjuntos):
    return InstanciaAuditoria(categorias=[str(k + 1) for k in range(r)],
                              interacciones=[frozenset(s) for s in conjuntos])


def test_voraz_no_optimo():
    inst = _inst_aud(6, [{0, 1, 2}, {3, 4, 5}, {0, 1, 3, 4}])
    assert auditoria.voraz(inst).tamano == 3
    assert len(auditoria.exacta(inst)) == 2


def test_infactible():
    inst = _inst_aud(3, [{0}, {1}])
    assert auditoria.verificar_factibilidad(inst) == (False, ["3"])
    with pytest.raises(auditoria.AuditoriaInfactible):
        auditoria.voraz(inst)


@pytest.mark.parametrize("semilla", range(40))
def test_voraz_cubre_y_respeta_cota(semilla):
    caso = caso_desde_dict(generar_caso("t", 1, 1, n_inter=random.Random(semilla).randint(1, 10),
                                        r=random.Random(semilla + 99).randint(0, 14), semilla=semilla))
    inst = caso.auditoria
    res = auditoria.voraz(inst, registrar_traza=True)
    assert res.traza["verificacion"]["cubre_todas_las_categorias"]
    opt = auditoria.exacta(inst)
    assert auditoria.cubre_todo(inst, opt)
    assert len(opt) <= res.tamano <= auditoria.armonico(inst.d) * len(opt) + 1e-9


@pytest.mark.parametrize("semilla", range(40))
def test_exacta_por_categorias_igual_a_fuerza_bruta(semilla):
    rng = random.Random(1000 + semilla)
    caso = caso_desde_dict(generar_caso("t", 1, 1, n_inter=rng.randint(1, 12), r=rng.randint(0, 12),
                                        semilla=semilla, p=rng.choice([0.15, 0.3, 0.5])))
    inst = caso.auditoria
    por_categorias = auditoria.exacta_por_categorias(inst)
    fuerza_bruta = auditoria.exacta(inst)
    assert auditoria.cubre_todo(inst, por_categorias)
    assert len(por_categorias) == len(fuerza_bruta)
    assert len(set(por_categorias)) == len(por_categorias)  # sin interacciones repetidas


def test_exacta_por_categorias_limite():
    inst = _inst_aud(17, [set(range(9)), set(range(9, 17))])
    assert auditoria.exacta_por_categorias(inst, max_r=16) is None
    # con r > 16 y n <= 20 se usa la fuerza bruta
    seleccion, metodo = auditoria.optimo_exacto(inst, max_r=16, max_n=20)
    assert metodo == auditoria.METODO_FUERZA_BRUTA and len(seleccion) == 2
    # con los dos métodos fuera de su límite, la verificación se omite
    seleccion, motivo = auditoria.optimo_exacto(inst, max_r=16, max_n=1)
    assert seleccion is None and motivo.startswith("omitida")
    # con r pequeño se usa la programación dinámica sobre categorías
    _, metodo = auditoria.optimo_exacto(_inst_aud(2, [{0}, {1}]))
    assert metodo == auditoria.METODO_POR_CATEGORIAS


# ------------------------------------------------------------ Lectura de casos

def test_formatos_equivalentes():
    a = caso_desde_dict({"aceleracion": {"presupuesto": 3, "etapas": [[4, 1, 2]]},
                         "auditoria": {"categorias": 2, "interacciones": [[1, 2]]}})
    b = caso_desde_dict({"aceleracion": {"presupuesto": 3, "etapas": [{"t": 4, "c": 1, "d": 2}]},
                         "auditoria": {"categorias": ["x", "y"],
                                       "interacciones": [{"id": "1", "cubre": ["x", "y"]}]}})
    ea, eb = a.aceleracion.etapas[0], b.aceleracion.etapas[0]
    assert (ea.t, ea.c, ea.d) == (eb.t, eb.c, eb.d)
    assert a.auditoria.interacciones == b.auditoria.interacciones


@pytest.mark.parametrize("datos", [
    {"aceleracion": {"presupuesto": 3, "etapas": [[4, 1, 5]]}},           # d > t
    {"aceleracion": {"presupuesto": 2.5, "etapas": [[4, 1, 2]]}},         # B no entero
    {"aceleracion": {"presupuesto": 3, "etapas": [[4, 1.5, 2]]}},         # c no entero
    {"auditoria": {"categorias": 2, "interacciones": [[1, 3]]}},          # categoría fuera de rango
    {"auditoria": {"categorias": ["a"], "interacciones": [["b"]]}},       # categoría desconocida
    {"id": "vacio"},                                                     # sin partes
    {"aceleracion": [1, 2]},                                             # parte que no es objeto
    {"aceleracion": {"presupuesto": 3, "etapas": 5}},                    # etapas no es lista
    {"auditoria": "x"},                                                  # parte que no es objeto
    {"auditoria": {"categorias": 2, "interacciones": 7}},                # interacciones no es lista
])
def test_errores_de_formato(datos):
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


def test_generador_reproducible():
    assert json.dumps(generar_caso("x", 8, 20, 6, 9, semilla=5)) == \
        json.dumps(generar_caso("x", 8, 20, 6, 9, semilla=5))


def test_archivo_con_bom_y_no_utf8(tmp_path):
    con_bom = tmp_path / "bom.json"
    con_bom.write_bytes(b"\xef\xbb\xbf" + json.dumps({"auditoria": {"categorias": 1, "interacciones": [[1]]}}).encode())
    assert cargar_caso(con_bom).auditoria.r == 1
    latin1 = tmp_path / "latin1.json"
    latin1.write_bytes('{"id": "año", "auditoria": {"categorias": 1, "interacciones": [[1]]}}'.encode("latin-1"))
    with pytest.raises(ErrorDeFormato):
        cargar_caso(latin1)


# ------------------------------------------------------------ Formato de la docente

CASO_MONITOR = Path(__file__).resolve().parent.parent / "casos_profesora" / "entrada_G3_mochila_20_nodos.json"


def test_caso_del_monitor():
    caso = cargar_caso(CASO_MONITOR)
    assert caso.formato == "docente"
    acel, aud = caso.aceleracion, caso.auditoria
    assert acel.n == 20 and acel.presupuesto == 72 and acel.duracion_normal == 501
    assert [e.nombre for e in acel.etapas] == [f"E{k:02d}" for k in range(1, 21)]

    # Parte 1: reducción 55 (óptimo confirmado aparte enumerando los 2^20 subconjuntos)
    res = aceleracion.resolver(acel, registrar_traza=True)
    assert res.reduccion == 55 and res.costo == 72 and res.duracion_minima == 446
    assert res.ids_etapas_aceleradas == ["E02", "E03", "E04", "E06", "E08", "E12"]
    assert all(res.traza["verificacion"].values())

    # Parte 2: el voraz elige E01, E16, E06, E03 y el óptimo exacto también usa 4
    assert aud.n == 20 and aud.r == 12 and aud.d == 4
    voraz = auditoria.voraz(aud)
    assert voraz.seleccion == ["E01", "E16", "E06", "E03"]
    opt = auditoria.exacta_por_categorias(aud)
    assert auditoria.cubre_todo(aud, opt) and len(opt) == 4

    # Los campos de las variantes ahora se usan: auditoría ponderada y presupuesto conjunto
    assert caso.presupuesto_conjunto == 100
    pond = caso.auditoria_ponderada
    assert pond is not None and pond.r == 12 and pond.n > aud.n  # completas + variaciones parciales
    assert pond.importancias[:3] == [4, 5, 2]
    assert ejecutar.partes_a_ejecutar(caso) == ["aceleracion", "auditoria", "auditoria_ponderada",
                                                "presupuesto_conjunto"]


def _docente_minimo():
    return {
        "parametros": {"numero_etapas": 3, "presupuesto_aceleracion_B": 4, "numero_categorias_riesgo": 2},
        "flujo": [{"origen": "A", "destino": "B"}, {"origen": "B", "destino": "C"}],
        "categorias_riesgo": [{"id": "R1"}, {"id": "R2"}],
        "etapas": [
            {"id": "A", "duracion_normal": 5, "costo_aceleracion": 2, "reduccion_tiempo_si_acelera": 3,
             "riesgos_cubiertos_auditoria_completa": ["R1"]},
            {"id": "B", "duracion_normal": 4, "costo_aceleracion": 3, "reduccion_tiempo_si_acelera": 1,
             "riesgos_cubiertos_auditoria_completa": ["R2"]},
            {"id": "C", "duracion_normal": 6, "costo_aceleracion": 2, "reduccion_tiempo_si_acelera": 4,
             "riesgos_cubiertos_auditoria_completa": ["R1", "R2"]},
        ],
    }


def test_docente_reordena_la_cadena():
    datos = _docente_minimo()
    datos["etapas"].reverse()  # el archivo las lista C, B, A
    caso = caso_desde_dict(datos)
    assert [e.nombre for e in caso.aceleracion.etapas] == ["A", "B", "C"]
    assert caso.auditoria.nombres_interacciones == ["A", "B", "C"]
    assert any("otro orden" in nota for nota in caso.notas)
    res = aceleracion.resolver(caso.aceleracion)
    assert res.ids_etapas_aceleradas == ["A", "C"] and res.reduccion == 7


def _con_flujo(aristas):
    datos = _docente_minimo()
    datos["flujo"] = [{"origen": o, "destino": d} for o, d in aristas]
    return datos


def _con_conteo_erroneo():
    datos = _docente_minimo()
    datos["parametros"]["numero_etapas"] = 4
    return datos


@pytest.mark.parametrize("datos", [
    _con_flujo([("A", "B"), ("B", "C"), ("C", "A")]),   # ciclo
    _con_flujo([("A", "B"), ("A", "B"), ("B", "C")]),   # arista repetida
    _con_flujo([("A", "A"), ("B", "C")]),               # etapa que apunta a sí misma
    _con_flujo([("A", "B"), ("B", "X")]),     # etapa desconocida
    _con_conteo_erroneo(),                    # numero_etapas no coincide
])
def test_docente_errores(datos):
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(copy.deepcopy(datos))


def test_docente_flujo_no_cadena_es_dag():
    # Desde la versión 0.3.0 una bifurcación o una etapa sin aristas son etapas en paralelo
    bifurcacion = caso_desde_dict(_con_flujo([("A", "B"), ("A", "C")]))
    assert not bifurcacion.aceleracion.es_cadena and bifurcacion.aceleracion.m == 2
    suelta = caso_desde_dict(_con_flujo([("A", "B")]))
    assert not suelta.aceleracion.es_cadena and suelta.aceleracion.m == 1


# ------------------------------------------------------------ Ejecución por línea de comandos

def test_nombre_archivo():
    assert ejecutar.nombre_archivo("caso_01") == "caso_01"
    assert ejecutar.nombre_archivo("a/b:c*") == "a_b_c_"
    assert ejecutar.nombre_archivo(" . ") == "caso"
    assert ejecutar.nombre_archivo("con") == "_con"


def test_ejecucion_continua_con_casos_malos(tmp_path):
    casos = tmp_path / "casos"
    casos.mkdir()
    bueno = {"auditoria": {"categorias": 1, "interacciones": [[1]]}}
    (casos / "a_etapas_num.json").write_text('{"aceleracion": {"presupuesto": 3, "etapas": 5}}')
    (casos / "b_latin1.json").write_bytes('{"id": "ñ"}'.encode("latin-1"))
    (casos / "c_id_barra.json").write_text(json.dumps({"id": "x/y", **bueno}))
    (casos / "d_dup.json").write_text(json.dumps({"id": "rep", **bueno}))
    (casos / "e_dup.json").write_text(json.dumps({"id": "rep", **bueno}))
    salida = tmp_path / "res"
    assert ejecutar.main([str(casos), "--salida", str(salida), "--repeticiones", "1"]) == 2
    escritos = {p.name for p in salida.glob("*.json")}
    assert escritos == {"x_y.json", "rep.json", "rep_2.json"}
    filas = (salida / "resumen.csv").read_text(encoding="utf-8").splitlines()
    assert len(filas) == 1 + 5  # encabezado + 2 errores de lectura + 3 casos


def test_repeticiones_debe_ser_positivo(tmp_path):
    with pytest.raises(SystemExit):
        ejecutar.main(["casos", "--salida", str(tmp_path), "--repeticiones", "0"])
