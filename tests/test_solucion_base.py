"""Pruebas de la solución base. Ejecutar con:  python -m pytest -q"""

import copy
import json
import random
from itertools import combinations
from pathlib import Path

import pytest

from ruta import aceleracion, auditoria, ejecutar, paralelo, presupuesto_conjunto
from ruta.generador import generar_caso
from ruta.io_casos import ErrorDeFormato, cargar_caso, caso_desde_dict
from ruta.modelos import (
    Etapa,
    InstanciaAceleracion,
    InstanciaAuditoria,
    InstanciaParalelo,
    InstanciaPresupuestoConjunto,
)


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


def _inst_aud_ponderada(r, conjuntos, costos):
    return InstanciaAuditoria(
        categorias=[str(k + 1) for k in range(r)],
        interacciones=[frozenset(s) for s in conjuntos],
        costos_interacciones=costos,
    )


def _costo_exhaustivo(inst):
    mejor = float("inf")
    for mascara in range(1 << inst.n):
        cubiertas = 0
        costo = 0
        for j, categorias in enumerate(inst.interacciones):
            if mascara >> j & 1:
                for categoria in categorias:
                    cubiertas |= 1 << categoria
                costo += inst.costos_interacciones[j]
        if cubiertas == (1 << inst.r) - 1:
            mejor = min(mejor, costo)
    return mejor


def test_voraz_ponderada_cubre_y_suma_costos_con_repetidas():
    inst = _inst_aud_ponderada(
        3, [{0, 1}, {0, 1}, {2}, set()], [4, 1, 1, 0]
    )
    res = auditoria.voraz_ponderada(inst, registrar_traza=True)
    assert res.seleccion == ["2", "3"]
    assert res.tamano == 2 and res.costo_total == 2
    assert res.traza["verificacion"]["cubre_todas_las_categorias"]
    assert all(p["cantidad_nuevas"] > 0 for p in res.traza["elecciones"])


def test_exacta_ponderada_compara_con_fuerza_bruta():
    inst = _inst_aud_ponderada(
        4, [{0, 1}, {1, 2}, {2, 3}, {0, 3}, {0, 1, 2, 3}], [2, 2, 2, 2, 7]
    )
    voraz = auditoria.voraz_ponderada(inst)
    optimo = auditoria.exacta_ponderada(inst)
    assert optimo is not None
    assert optimo.costo_total == _costo_exhaustivo(inst) == 4
    assert auditoria.cubre_todo(
        inst, [inst.nombres_interacciones.index(nombre) for nombre in optimo.seleccion]
    )
    assert voraz.costo_total >= optimo.costo_total


def test_ponderada_imposible_y_limite_exacto():
    inst = _inst_aud_ponderada(2, [{0}], [1])
    with pytest.raises(auditoria.AuditoriaInfactible):
        auditoria.voraz_ponderada(inst)
    with pytest.raises(auditoria.AuditoriaInfactible):
        auditoria.exacta_ponderada(inst)
    assert auditoria.exacta_ponderada(_inst_aud_ponderada(
        1, [{0}], [1]), max_r=0
    ) is None


@pytest.mark.parametrize("costos", [[-1], [float("inf")], [float("nan")], [True], []])
def test_costos_ponderados_invalidos(costos):
    with pytest.raises(ValueError):
        _inst_aud_ponderada(1, [{0}], costos)


def test_lectura_y_resolucion_variante_1_g3():
    ruta = Path(__file__).resolve().parent.parent / "g3" / "variante_1.json"
    caso = cargar_caso(ruta)
    inst = caso.auditoria
    assert caso.formato == "docente"
    assert inst.n == 10 and inst.r == 8
    assert inst.costos_interacciones == [4, 5, 3, 6, 2, 7, 4, 3, 5, 4]
    res = auditoria.voraz_ponderada(inst, registrar_traza=True)
    opt = auditoria.exacta_ponderada(inst)
    assert opt is not None
    assert res.costo_total >= opt.costo_total
    assert res.traza["verificacion"]["cubre_todas_las_categorias"]
    assert opt.costo_total == _costo_exhaustivo(inst)


def _numero_minimo_exhaustivo(inst):
    universo = (1 << inst.r) - 1
    mascaras = [
        sum(1 << categoria for categoria in cobertura)
        for cobertura in inst.interacciones
    ]
    mejor = None
    for seleccion in range(1 << inst.n):
        union = 0
        cantidad = seleccion.bit_count()
        if mejor is not None and cantidad >= mejor:
            continue
        for indice, mascara in enumerate(mascaras):
            if seleccion >> indice & 1:
                union |= mascara
        if union == universo:
            mejor = cantidad
    return mejor


def test_v1_importancia_uniforme_equivale_al_set_cover_clasico():
    inst = InstanciaAuditoria(
        ["R1", "R2", "R3"],
        [frozenset({0, 1}), frozenset({1, 2}), frozenset({0})],
        ["A", "B", "C"],
        importancias_categorias=[1, 1, 1],
    )
    ponderada = auditoria.voraz_ponderada_por_importancia(inst, registrar_traza=True)
    clasica = auditoria.voraz(inst)
    assert ponderada.seleccion == clasica.seleccion
    assert ponderada.importancia_cubierta == ponderada.importancia_total == 3
    assert ponderada.d_w == inst.d
    assert ponderada.traza["cobertura_completa"]


def test_v1_ganancia_ponderada_y_desempate_determinista():
    inst = InstanciaAuditoria(
        ["R1", "R2", "R3", "R4"],
        [frozenset({1, 2, 3}), frozenset({0, 1}), frozenset({0, 2})],
        ["clasica", "pesada", "empate"],
        importancias_categorias=[1000, 1, 1, 1],
    )
    ponderada = auditoria.voraz_ponderada_por_importancia(inst, registrar_traza=True)
    clasica = auditoria.voraz(inst)
    assert ponderada.seleccion == ["pesada", "clasica"]
    assert clasica.seleccion[0] == "clasica"
    assert [paso["importancia_nueva"] for paso in ponderada.traza["elecciones"]] == [1001, 2]
    assert ponderada.importancia_cubierta == ponderada.importancia_total == 1003
    assert ponderada.d_w == 1001
    assert ponderada.traza["desempate"] == "índice menor de interacción"


def test_v1_importancia_empate_elige_primera_interaccion():
    inst = InstanciaAuditoria(
        ["R1", "R2"],
        [frozenset({0}), frozenset({1})],
        ["primera", "segunda"],
        importancias_categorias=[7, 7],
    )
    resultado = auditoria.voraz_ponderada_por_importancia(inst)
    assert resultado.seleccion == ["primera", "segunda"]


def test_v1_importancia_rechaza_instancia_no_cubrible():
    inst = InstanciaAuditoria(
        ["R1", "R2"], [frozenset({0})], importancias_categorias=[3, 5]
    )
    with pytest.raises(auditoria.AuditoriaInfactible):
        auditoria.voraz_ponderada_por_importancia(inst)


@pytest.mark.parametrize("importancias", [
    [0], [-1], [True], [1.0], ["2"], [], (1,),
])
def test_v1_importancias_invalidas(importancias):
    with pytest.raises(ValueError):
        InstanciaAuditoria(["R1"], [frozenset({0})],
                           importancias_categorias=importancias)


def test_v1_instancia_antigua_asigna_importancia_uniforme():
    inst = InstanciaAuditoria(["R1", "R2"], [frozenset({0}), frozenset({1})])
    assert inst.importancias_categorias == [1, 1]


def test_lector_v1_valida_importancias_y_usa_valores_oficiales():
    ruta = Path(__file__).resolve().parent.parent / "g3" / "variante_1.json"
    with ruta.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)
    caso = cargar_caso(ruta)
    assert caso.auditoria.importancias_categorias == [1] * 8

    incompleto = copy.deepcopy(datos)
    del incompleto["categorias_riesgo"][0]["importancia"]
    with pytest.raises(ErrorDeFormato, match="falta 'importancia'"):
        caso_desde_dict(incompleto)

    for valor in (0, -1, True, 1.0, "2"):
        invalido = copy.deepcopy(datos)
        invalido["categorias_riesgo"][0]["importancia"] = valor
        with pytest.raises(ErrorDeFormato, match="entero positivo"):
            caso_desde_dict(invalido)

    anterior = copy.deepcopy(datos)
    for categoria in anterior["categorias_riesgo"]:
        del categoria["importancia"]
    caso_anterior = caso_desde_dict(anterior)
    assert caso_anterior.auditoria.importancias_categorias == [1] * 8
    assert any("importancias" in nota for nota in caso_anterior.notas)


@pytest.mark.parametrize("semilla", range(30))
def test_v1_optimo_por_cantidad_dp_igual_a_enumeracion_independiente(semilla):
    rng = random.Random(12000 + semilla)
    n = rng.randint(1, 7)
    r = rng.randint(1, 6)
    coberturas = [set() for _ in range(n)]
    for categoria in range(r):
        coberturas[rng.randrange(n)].add(categoria)
    for cobertura in coberturas:
        for categoria in range(r):
            if rng.random() < 0.2:
                cobertura.add(categoria)
    inst = InstanciaAuditoria(
        [f"R{k}" for k in range(r)],
        [frozenset(cobertura) for cobertura in coberturas],
        importancias_categorias=[rng.randint(1, 20) for _ in range(r)],
    )
    exacta = auditoria.exacta_por_categorias(inst)
    voraz = auditoria.voraz_ponderada_por_importancia(inst)
    assert exacta is not None
    assert len(exacta) == _numero_minimo_exhaustivo(inst)
    assert voraz.importancia_cubierta == sum(inst.importancias_categorias)
    assert voraz.tamano <= auditoria.armonico(voraz.d_w) * len(exacta) + 1e-9


def test_cli_v1_informa_importancia_y_conserva_resultado_por_costo():
    ruta = Path(__file__).resolve().parent.parent / "g3" / "variante_1.json"
    caso = cargar_caso(ruta)
    salida = ejecutar.ejecutar_caso(caso, 1, 20)
    auditoria_salida = salida["auditoria"]
    assert auditoria_salida["resultado"]["d_w"] == 3
    assert auditoria_salida["resultado"]["importancia_cubierta"] == 8
    assert auditoria_salida["verificacion_exacta"]["optimo_numero_de_auditorias"] == 3
    assert "cobertura_ponderada_por_costo" in auditoria_salida
    texto = ejecutar.traza_legible(salida)
    assert "cobertura ponderada por importancia" in texto
    assert "Resultado separado por costo de auditoría" in texto
    fila = ejecutar._fila_resumen(salida, "auditoria")
    assert fila["resultado"] == 3
    assert "cota H_d_w" in fila["detalle"]


def test_v2_dp_permite_auditoria_y_aceleracion_simultaneas():
    auditorias = InstanciaAuditoria(
        ["R1"], [frozenset({0}), frozenset({0})], ["E01", "E02"], [2, 8]
    )
    inst = InstanciaPresupuestoConjunto(
        [Etapa(10, 2, 5, "E01"), Etapa(5, 2, 1, "E02")],
        auditorias,
        presupuesto=4,
    )
    res = presupuesto_conjunto.resolver(inst, registrar_traza=True)
    assert res.auditorias == ["E01"]
    assert res.aceleraciones == ["E01"]
    assert res.ambas_acciones == ["E01"]
    assert res.presupuesto_utilizado == res.presupuesto_total == 4
    assert res.reduccion_total == 5 and res.duracion_resultante == 10
    assert res.riesgos_cubiertos == ["R1"]
    assert res.traza["cobertura_completa"] and res.traza["presupuesto_respetado"]
    referencia = presupuesto_conjunto.exhaustiva(inst)
    assert referencia is not None
    assert (res.reduccion_total, res.presupuesto_utilizado) == (
        referencia.reduccion_total, referencia.presupuesto_utilizado
    )


def test_v2_no_combina_acciones_si_no_alcanzan_presupuesto():
    inst = InstanciaPresupuestoConjunto(
        [Etapa(10, 2, 5, "E01")],
        InstanciaAuditoria(["R1"], [frozenset({0})], ["E01"], [2]),
        presupuesto=3,
    )
    res = presupuesto_conjunto.resolver(inst)
    assert res.auditorias == ["E01"]
    assert res.aceleraciones == []
    assert res.ambas_acciones == []
    assert res.presupuesto_utilizado == 2
    assert res.reduccion_total == 0


def test_v2_cobertura_repetida_y_etapa_sin_cobertura_nueva():
    inst = InstanciaPresupuestoConjunto(
        [
            Etapa(4, 1, 1, "E01"),
            Etapa(4, 2, 2, "E02"),
            Etapa(4, 1, 3, "E03"),
        ],
        InstanciaAuditoria(
            ["R1", "R2"],
            [frozenset({0}), frozenset({0}), frozenset({1})],
            ["E01", "E02", "E03"],
            [1, 4, 2],
        ),
        presupuesto=4,
    )
    res = presupuesto_conjunto.resolver(inst, registrar_traza=True)
    assert res.riesgos_cubiertos == ["R1", "R2"]
    assert res.auditorias == ["E01", "E03"]
    assert "E02" not in res.auditorias
    assert res.presupuesto_utilizado <= 4
    assert res.traza["decisiones_por_etapa"][1]["auditar"] is False


def test_v2_rechaza_cobertura_imposible_y_presupuesto_insuficiente():
    imposible = InstanciaPresupuestoConjunto(
        [Etapa(1, 1, 0, "E01")],
        InstanciaAuditoria(["R1", "R2"], [frozenset({0})], ["E01"], [1]),
        presupuesto=10,
    )
    with pytest.raises(presupuesto_conjunto.PresupuestoConjuntoInfactible):
        presupuesto_conjunto.resolver(imposible)

    insuficiente = InstanciaPresupuestoConjunto(
        [Etapa(1, 0, 0, "E01")],
        InstanciaAuditoria(["R1"], [frozenset({0})], ["E01"], [2]),
        presupuesto=1,
    )
    with pytest.raises(presupuesto_conjunto.PresupuestoConjuntoInfactible):
        presupuesto_conjunto.resolver(insuficiente)


@pytest.mark.parametrize("semilla", range(30))
def test_v2_dp_igual_a_exhaustiva_en_instancias_pequenas(semilla):
    rng = random.Random(3000 + semilla)
    n = rng.randint(1, 6)
    r = rng.randint(1, 4)
    coberturas = [set() for _ in range(n)]
    for categoria in range(r):
        coberturas[rng.randrange(n)].add(categoria)
    for cobertura in coberturas:
        for categoria in range(r):
            if rng.random() < 0.25:
                cobertura.add(categoria)
    costos_auditoria = [rng.randint(0, 5) for _ in range(n)]
    etapas = [
        Etapa(
            (duracion := rng.randint(1, 10)),
            rng.randint(0, 5),
            rng.randint(0, duracion),
            f"E{i + 1}",
        )
        for i in range(n)
    ]
    inst = InstanciaPresupuestoConjunto(
        etapas,
        InstanciaAuditoria(
            [f"R{k + 1}" for k in range(r)],
            [frozenset(c) for c in coberturas],
            [e.nombre for e in etapas],
            costos_auditoria,
        ),
        rng.randint(0, 15),
    )
    try:
        dp = presupuesto_conjunto.resolver(inst)
    except presupuesto_conjunto.PresupuestoConjuntoInfactible:
        with pytest.raises(presupuesto_conjunto.PresupuestoConjuntoInfactible):
            presupuesto_conjunto.exhaustiva(inst)
    else:
        referencia = presupuesto_conjunto.exhaustiva(inst)
        assert referencia is not None
        assert dp.reduccion_total == referencia.reduccion_total
        assert dp.presupuesto_utilizado == referencia.presupuesto_utilizado
        assert dp.presupuesto_utilizado <= inst.presupuesto
        assert dp.riesgos_cubiertos == [f"R{k + 1}" for k in range(r)]


def test_v2_lee_y_resuelve_json_oficial_y_compara_referencia():
    ruta = Path(__file__).resolve().parent.parent / "g3" / "variante_2.json"
    caso = cargar_caso(ruta)
    conjunta = caso.instancia_conjunta
    assert caso.variante == "presupuesto_conjunto"
    assert caso.aceleracion is None and caso.auditoria is None
    assert conjunta is not None
    assert conjunta.presupuesto == 30
    assert len(conjunta.etapas) == 10
    assert conjunta.auditoria.r == 6 and conjunta.auditoria.n == 10
    assert conjunta.auditoria.costos_interacciones == [3, 4, 3, 4, 5, 8, 8, 8, 8, 9]
    salida = ejecutar.ejecutar_caso(caso, 1, 20)
    resultado = salida["presupuesto_conjunto"]["resultado"]
    comparacion = salida["presupuesto_conjunto"]["verificacion_exhaustiva"]
    assert resultado["factible"]
    assert resultado["presupuesto_utilizado"] <= resultado["presupuesto_total"] == 30
    assert resultado["riesgos_cubiertos"] == [f"R{k}" for k in range(1, 7)]
    assert comparacion["coincide_con_dp"]


def test_v2_mantiene_ignorada_la_importancia_de_categoria():
    ruta = Path(__file__).resolve().parent.parent / "g3" / "variante_2.json"
    with ruta.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)
    original = caso_desde_dict(copy.deepcopy(datos))
    datos["categorias_riesgo"][0]["importancia"] = 0
    modificado = caso_desde_dict(datos)
    assert original.instancia_conjunta is not None
    assert modificado.instancia_conjunta is not None
    original_resultado = presupuesto_conjunto.resolver(
        original.instancia_conjunta
    ).como_dict()
    modificado_resultado = presupuesto_conjunto.resolver(
        modificado.instancia_conjunta
    ).como_dict()
    assert modificado_resultado == original_resultado


def test_set_cover_no_ponderado_sigue_igual():
    inst = _inst_aud(3, [{0, 1}, {1, 2}, {0, 2}])
    assert inst.costos_interacciones is None
    assert auditoria.voraz(inst).seleccion == ["1", "2"]


# ------------------------------------------------------------ Variante 3: DAG paralelo

def _referencia_rutas_dag(inst):
    sucesores = {etapa.nombre: [] for etapa in inst.etapas}
    predecesores = {etapa.nombre: [] for etapa in inst.etapas}
    for origen, destino in inst.dependencias:
        sucesores[origen].append(destino)
        predecesores[destino].append(origen)
    rutas = []

    def recorrer(actual, ruta):
        if not sucesores[actual]:
            rutas.append(ruta)
        for siguiente in sucesores[actual]:
            recorrer(siguiente, ruta + [siguiente])

    for nombre in sucesores:
        if not predecesores[nombre]:
            recorrer(nombre, [nombre])
    return rutas


def _referencia_paralelo_por_rutas(inst):
    por_id = {etapa.nombre: etapa for etapa in inst.etapas}
    rutas = _referencia_rutas_dag(inst)
    mejor = None
    for mascara in range(1 << len(inst.etapas)):
        aceleradas = tuple(sorted(
            etapa.nombre for indice, etapa in enumerate(inst.etapas)
            if mascara >> indice & 1
        ))
        costo = sum(por_id[nombre].c for nombre in aceleradas)
        if costo > inst.presupuesto:
            continue
        aceleradas_set = set(aceleradas)
        duracion = max(
            sum(
                por_id[nombre].t - (
                    por_id[nombre].d if nombre in aceleradas_set else 0
                )
                for nombre in ruta
            )
            for ruta in rutas
        )
        candidato = (duracion, costo, aceleradas)
        if mejor is None or candidato < mejor:
            mejor = candidato
    return mejor


def test_v3_lee_json_oficial_y_calcula_dag_y_ruta_critica():
    ruta_json = Path(__file__).resolve().parent.parent / "g3" / "variante_3.json"
    caso = cargar_caso(ruta_json)
    inst = caso.instancia_paralelo
    assert caso.variante == "paralelo_sin_cruce"
    assert inst is not None
    assert caso.aceleracion is None and caso.auditoria is None
    assert len(inst.etapas) == 10 and len(inst.dependencias) == 11
    assert inst.presupuesto == 20

    orden = paralelo.orden_topologico(inst)
    posicion = {nombre: indice for indice, nombre in enumerate(orden)}
    assert all(posicion[o] < posicion[d] for o, d in inst.dependencias)
    duracion, rutas = paralelo.calcular_ruta_critica(inst)
    assert duracion == 69
    assert rutas == [["E01", "E02", "E03", "E04", "E10"]]

    resultado = paralelo.resolver(inst)
    referencia = _referencia_paralelo_por_rutas(inst)
    assert (resultado.duracion_optimizada, resultado.presupuesto_utilizado,
            tuple(resultado.etapas_aceleradas)) == referencia
    assert resultado.duracion_inicial == 69
    assert resultado.rutas_criticas_iniciales == [
        ["E01", "E02", "E03", "E04", "E10"]
    ]
    assert resultado.traza["combinaciones_totales"] == 2**10
    assert resultado.traza["combinaciones_descartadas_por_presupuesto"] > 0
    assert all(resultado.traza["verificacion"].values())

    salida = ejecutar.ejecutar_caso(caso, 1, 20)
    assert "paralelo" in salida
    assert "auditoria" not in salida and "aceleracion" not in salida
    texto = ejecutar.traza_legible(salida)
    assert "Duración inicial = 69" in texto
    assert "Rutas críticas finales" in texto
    resumen = ejecutar._fila_resumen(salida, "paralelo")
    assert resumen["resultado"] == resultado.duracion_optimizada
    assert "ruta crítica" in resumen["detalle"]


def test_v3_identifica_las_tres_rutas_oficiales():
    inst = cargar_caso(
        Path(__file__).resolve().parent.parent / "g3" / "variante_3.json"
    ).instancia_paralelo
    assert inst is not None
    rutas = _referencia_rutas_dag(inst)
    duraciones = {
        tuple(ruta): sum(
            next(etapa.t for etapa in inst.etapas if etapa.nombre == nombre)
            for nombre in ruta
        )
        for ruta in rutas
    }
    assert duraciones == {
        ("E01", "E02", "E03", "E04", "E10"): 69,
        ("E01", "E05", "E06", "E07", "E10"): 65,
        ("E01", "E08", "E09", "E10"): 49,
    }


def test_v3_ruta_critica_empatada_y_cambio_tras_aceleracion():
    inst = InstanciaParalelo(
        etapas=[
            Etapa(0, 0, 0, "S"),
            Etapa(10, 1, 5, "A"),
            Etapa(9, 1, 4, "B"),
            Etapa(0, 0, 0, "T"),
        ],
        dependencias=[("S", "A"), ("S", "B"), ("A", "T"), ("B", "T")],
        presupuesto=2,
    )
    duracion_inicial, rutas_iniciales = paralelo.calcular_ruta_critica(inst)
    assert duracion_inicial == 10
    assert rutas_iniciales == [["S", "A", "T"]]
    duracion_a, rutas_a = paralelo.calcular_ruta_critica(inst, {"A"})
    assert duracion_a == 9
    assert rutas_a == [["S", "B", "T"]]

    resultado = paralelo.resolver(inst)
    assert resultado.etapas_aceleradas == ["A", "B"]
    assert resultado.duracion_optimizada == 5
    assert resultado.rutas_criticas_finales == [
        ["S", "A", "T"], ["S", "B", "T"]
    ]


def test_v3_desempata_lexicograficamente_y_respeta_presupuesto_cero():
    serial = InstanciaParalelo(
        [Etapa(5, 1, 1, "A"), Etapa(5, 1, 1, "B")],
        [("A", "B")],
        presupuesto=1,
    )
    assert paralelo.resolver(serial).etapas_aceleradas == ["A"]

    cero = InstanciaParalelo(serial.etapas, serial.dependencias, presupuesto=0)
    resultado = paralelo.resolver(cero)
    assert resultado.etapas_aceleradas == []
    assert resultado.presupuesto_utilizado == 0
    assert resultado.duracion_optimizada == 10


def test_v3_acepta_reduccion_cero_y_no_acelera_sin_beneficio():
    inst = InstanciaParalelo([Etapa(3, 1, 0, "A")], [], presupuesto=1)
    resultado = paralelo.resolver(inst)
    assert resultado.etapas_aceleradas == []
    assert resultado.etapas[0]["duracion_efectiva"] == 3


def test_v3_detecta_empate_de_rutas_con_duraciones_decimales():
    inst = InstanciaParalelo(
        [
            Etapa(0.1, 0, 0, "A"),
            Etapa(0.2, 0, 0, "B"),
            Etapa(0.3, 0, 0, "C"),
            Etapa(0, 0, 0, "T"),
        ],
        [("A", "B"), ("B", "T"), ("C", "T")],
        presupuesto=0,
    )
    duracion, rutas = paralelo.calcular_ruta_critica(inst)
    assert duracion == 0.3
    assert rutas == [["A", "B", "T"], ["C", "T"]]


@pytest.mark.parametrize("instancia", [
    InstanciaParalelo(
        [Etapa(1, 0, 0, "A"), Etapa(1, 0, 0, "B")],
        [("A", "B"), ("B", "A")],
        0,
    ),
    InstanciaParalelo(
        [Etapa(1, 0, 0, "A")],
        [("A", "X")],
        0,
    ),
    InstanciaParalelo(
        [Etapa(1, 0, 0, "A"), Etapa(1, 0, 0, "A")],
        [],
        0,
    ),
    InstanciaParalelo([Etapa(1, -1, 0, "A")], [], 0),
    InstanciaParalelo([Etapa(float("inf"), 0, 0, "A")], [], 0),
    InstanciaParalelo([Etapa(1, 0, 2, "A")], [], 0),
    InstanciaParalelo([Etapa(1, 0, 0, "A")], [], -1),
])
def test_v3_rechaza_dag_o_datos_invalidos(instancia):
    with pytest.raises(paralelo.ErrorInstanciaParalelo):
        paralelo.orden_topologico(instancia)


def test_v3_lector_rechaza_ciclo_y_dependencia_desconocida():
    ruta_json = Path(__file__).resolve().parent.parent / "g3" / "variante_3.json"
    with ruta_json.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)
    ciclo = copy.deepcopy(datos)
    ciclo["flujo"].append({"origen": "E10", "destino": "E01"})
    with pytest.raises(ErrorDeFormato, match="ciclo"):
        caso_desde_dict(ciclo)

    desconocida = copy.deepcopy(datos)
    desconocida["flujo"][0]["destino"] = "NO_EXISTE"
    with pytest.raises(ErrorDeFormato, match="desconocida"):
        caso_desde_dict(desconocida)


@pytest.mark.parametrize(("campo", "valor"), [
    ("costo_aceleracion", -1),
    ("costo_aceleracion", float("inf")),
    ("duracion_normal", float("inf")),
    ("reduccion_tiempo_si_acelera", -1),
    ("reduccion_tiempo_si_acelera", 11),
])
def test_v3_lector_rechaza_datos_de_etapa_invalidos(campo, valor):
    ruta_json = Path(__file__).resolve().parent.parent / "g3" / "variante_3.json"
    with ruta_json.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)
    datos["etapas"][0][campo] = valor
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


@pytest.mark.parametrize("semilla", range(30))
def test_v3_enumeracion_contra_referencia_independiente(semilla):
    rng = random.Random(9000 + semilla)
    n = rng.randint(1, 7)
    etapas = []
    for indice in range(n):
        duracion = rng.randint(1, 9)
        etapas.append(Etapa(
            duracion, rng.randint(0, 5), rng.randint(0, duracion), f"N{indice:02d}"
        ))
    dependencias = [
        (f"N{i:02d}", f"N{j:02d}")
        for i in range(n)
        for j in range(i + 1, n)
        if rng.random() < 0.3
    ]
    inst = InstanciaParalelo(etapas, dependencias, rng.randint(0, 12))
    resultado = paralelo.resolver(inst)
    referencia = _referencia_paralelo_por_rutas(inst)
    assert (
        resultado.duracion_optimizada,
        resultado.presupuesto_utilizado,
        tuple(resultado.etapas_aceleradas),
    ) == referencia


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

    # Los campos de las variantes quedan registrados como no usados
    assert any("no usados" in nota for nota in caso.notas)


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


@pytest.mark.parametrize("costo", [-1, "3", float("inf"), float("nan"), True])
def test_docente_rechaza_costos_auditoria_invalidos(costo):
    datos = _docente_minimo()
    for etapa in datos["etapas"]:
        etapa["costo_auditoria"] = 1
    datos["etapas"][0]["costo_auditoria"] = costo
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


def test_docente_exige_costo_por_interaccion_en_variante_ponderada():
    datos = _docente_minimo()
    datos["parametros"]["variante"] = "auditoria_ponderada"
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


def test_docente_rechaza_costos_de_auditoria_incompletos():
    datos = _docente_minimo()
    for etapa in datos["etapas"]:
        etapa["costo_auditoria"] = 1
    del datos["etapas"][1]["costo_auditoria"]
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(datos)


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
    _con_flujo([("A", "B"), ("A", "C")]),     # bifurcación: etapas en paralelo
    _con_flujo([("A", "B")]),                 # la etapa C queda por fuera de la cadena
    _con_flujo([("A", "B"), ("B", "X")]),     # etapa desconocida
    _con_conteo_erroneo(),                    # numero_etapas no coincide
])
def test_docente_errores(datos):
    with pytest.raises(ErrorDeFormato):
        caso_desde_dict(copy.deepcopy(datos))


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
