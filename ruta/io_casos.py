"""Lectura y validación de casos de prueba en formato JSON.

Este es el ÚNICO módulo que conoce el formato de archivo. Si los casos de la
docente llegan en otro formato, basta con agregar un lector aquí sin tocar la
lógica de los algoritmos. `caso_desde_dict` detecta el formato de cada archivo:

1. Formato de la docente (reconocido por los campos "parametros" y "etapas"),
   el del caso de prueba entregado por el monitor:

{
  "parametros": {"numero_etapas": 20, "presupuesto_aceleracion_B": 72,
                 "numero_categorias_riesgo": 12, ...},
  "flujo": [ {"origen": "E01", "destino": "E02"}, ... ],
  "categorias_riesgo": [ {"id": "R01", "categoria": "sesgo", "importancia": 4}, ... ],
  "etapas": [ {"id": "E01", "duracion_normal": 18, "costo_aceleracion": 7,
               "reduccion_tiempo_si_acelera": 5,
               "riesgos_cubiertos_auditoria_completa": ["R01", "R02"],
               "variaciones_auditoria": [...]}, ... ]
}

   En las variantes secuenciales, el flujo debe ser una cadena simple que
   recorra todas las etapas. `paralelo_sin_cruce` conserva el flujo como un DAG
   y no procesa los campos de auditoría. Cada etapa es una interacción
   candidata solo en las variantes que utilizan auditoría.

2. Formato propio del proyecto (ver README para ejemplos completos):

{
  "id": "caso_01",
  "aceleracion": {
    "presupuesto": 6,
    "etapas": [ {"t": 5, "c": 3, "d": 2}, [8, 4, 5], ... ]
  },
  "auditoria": {
    "categorias": 5                      # o una lista de nombres ["sesgo", ...]
    "interacciones": [ [1, 2, 3], {"id": "I2", "cubre": [3, 4]}, ... ]
  }
}

Cualquiera de las dos partes puede omitirse.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .modelos import (
    Caso,
    Etapa,
    InstanciaAceleracion,
    InstanciaAuditoria,
    InstanciaParalelo,
    InstanciaPresupuestoConjunto,
)
from .paralelo import ErrorInstanciaParalelo, orden_topologico


class ErrorDeFormato(ValueError):
    """El caso no cumple el formato o las condiciones de la formalización."""


def _entero(valor: Any, campo: str) -> int:
    if isinstance(valor, bool):
        raise ErrorDeFormato(f"{campo} debe ser un entero, se recibió {valor!r}")
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    raise ErrorDeFormato(f"{campo} debe ser un entero, se recibió {valor!r}")


def _numero(valor: Any, campo: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErrorDeFormato(f"{campo} debe ser numérico, se recibió {valor!r}")
    return valor


def _costo_auditoria(valor: Any, campo: str) -> int | float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErrorDeFormato(f"{campo} debe ser un número finito >= 0, se recibió {valor!r}")
    if valor < 0 or (isinstance(valor, float) and not math.isfinite(valor)):
        raise ErrorDeFormato(f"{campo} debe ser un número finito >= 0, se recibió {valor!r}")
    return valor


def _lista(valor: Any, campo: str) -> list:
    if not isinstance(valor, list):
        raise ErrorDeFormato(f"{campo} debe ser una lista, se recibió {valor!r}")
    return valor


def _leer_aceleracion(datos: dict) -> InstanciaAceleracion:
    if not isinstance(datos, dict):
        raise ErrorDeFormato("'aceleracion' debe ser un objeto JSON")
    if "presupuesto" not in datos or "etapas" not in datos:
        raise ErrorDeFormato("'aceleracion' debe tener 'presupuesto' y 'etapas'")
    B = _entero(datos["presupuesto"], "presupuesto")
    if B < 0:
        raise ErrorDeFormato(f"el presupuesto debe ser >= 0, se recibió {B}")
    _lista(datos["etapas"], "etapas")
    etapas: list[Etapa] = []
    for i, e in enumerate(datos["etapas"], start=1):
        if isinstance(e, dict):
            t, c, d, nombre = e.get("t"), e.get("c"), e.get("d"), str(e.get("nombre", ""))
        elif isinstance(e, (list, tuple)) and len(e) == 3:
            (t, c, d), nombre = e, ""
        else:
            raise ErrorDeFormato(f"etapa {i}: use {{'t','c','d'}} o [t, c, d]")
        etapas.append(_etapa(t, c, d, nombre, f"etapa {i}"))
    return InstanciaAceleracion(etapas=etapas, presupuesto=B)


def _etapa(t: Any, c: Any, d: Any, nombre: str, etiqueta: str) -> Etapa:
    """Valida las condiciones de la formalización: c entero >= 0 y 0 <= d <= t."""
    t = _numero(t, f"{etiqueta}: t")
    c = _entero(c, f"{etiqueta}: c")
    d = _numero(d, f"{etiqueta}: d")
    if c < 0:
        raise ErrorDeFormato(f"{etiqueta}: el costo c debe ser >= 0")
    if not (0 <= d <= t):
        raise ErrorDeFormato(f"{etiqueta}: se exige 0 <= d <= t (d={d}, t={t})")
    return Etapa(t=t, c=c, d=d, nombre=nombre)


def _leer_auditoria(datos: dict) -> InstanciaAuditoria:
    if not isinstance(datos, dict):
        raise ErrorDeFormato("'auditoria' debe ser un objeto JSON")
    if "categorias" not in datos or "interacciones" not in datos:
        raise ErrorDeFormato("'auditoria' debe tener 'categorias' e 'interacciones'")
    _lista(datos["interacciones"], "interacciones")
    cats = datos["categorias"]
    if isinstance(cats, list):
        nombres = [str(x) for x in cats]
        if len(set(nombres)) != len(nombres):
            raise ErrorDeFormato("hay nombres de categorías repetidos")
        indice = {nombre: k for k, nombre in enumerate(nombres)}
    else:
        r = _entero(cats, "categorias")
        if r < 0:
            raise ErrorDeFormato("el número de categorías debe ser >= 0")
        nombres = [str(k + 1) for k in range(r)]
        indice = {}

    def a_indice(x: Any, j: int) -> int:
        if indice:  # categorías con nombre
            clave = str(x)
            if clave not in indice:
                raise ErrorDeFormato(f"interacción {j}: categoría desconocida {x!r}")
            return indice[clave]
        k = _entero(x, f"interacción {j}: categoría")
        if not 1 <= k <= len(nombres):
            raise ErrorDeFormato(f"interacción {j}: categoría {k} fuera de 1..{len(nombres)}")
        return k - 1

    conjuntos: list[frozenset[int]] = []
    nombres_int: list[str] = []
    for j, s in enumerate(datos["interacciones"], start=1):
        if isinstance(s, dict):
            nombres_int.append(str(s.get("id", j)))
            elementos = s.get("cubre", [])
        else:
            nombres_int.append(str(j))
            elementos = s
        if not isinstance(elementos, list):
            raise ErrorDeFormato(f"interacción {j}: la cobertura debe ser una lista")
        conjuntos.append(frozenset(a_indice(x, j) for x in elementos))
    return InstanciaAuditoria(categorias=nombres, interacciones=conjuntos,
                              nombres_interacciones=nombres_int)


# ---------------------------------------------------------------- formato docente

def es_formato_docente(datos: Any) -> bool:
    return isinstance(datos, dict) and "parametros" in datos and "etapas" in datos


def _orden_de_la_cadena(ids: list[str], flujo: list) -> list[str]:
    """Devuelve las etapas en el orden de la cadena que describe el flujo.

    Exige una cadena simple que recorra todas las etapas: cada etapa con a lo
    sumo un sucesor y un predecesor, una sola etapa inicial y ningún ciclo.
    """
    conocidas = set(ids)
    sucesor: dict[str, str] = {}
    predecesor: dict[str, str] = {}
    for k, arista in enumerate(flujo, start=1):
        if not isinstance(arista, dict) or "origen" not in arista or "destino" not in arista:
            raise ErrorDeFormato(f"flujo {k}: use {{'origen', 'destino'}}")
        o, d = str(arista["origen"]), str(arista["destino"])
        for extremo in (o, d):
            if extremo not in conocidas:
                raise ErrorDeFormato(f"flujo {k}: etapa desconocida {extremo!r}")
        if o == d:
            raise ErrorDeFormato(f"flujo {k}: la etapa {o} apunta a sí misma")
        if o in sucesor:
            raise ErrorDeFormato(
                f"el flujo no es una cadena: la etapa {o} tiene más de un sucesor "
                f"({sucesor[o]} y {d}); esta variante requiere una cadena simple")
        if d in predecesor:
            raise ErrorDeFormato(
                f"el flujo no es una cadena: la etapa {d} tiene más de un predecesor "
                f"({predecesor[d]} y {o}); esta variante requiere una cadena simple")
        sucesor[o], predecesor[d] = d, o

    iniciales = [e for e in ids if e not in predecesor]
    if len(iniciales) != 1:
        raise ErrorDeFormato(
            f"el flujo no es una cadena que recorra todas las etapas: hay {len(iniciales)} "
            f"etapas sin predecesor {iniciales}")
    orden = [iniciales[0]]
    while orden[-1] in sucesor and len(orden) <= len(ids):
        orden.append(sucesor[orden[-1]])
    if len(orden) != len(ids):
        fuera = sorted(conocidas - set(orden))
        raise ErrorDeFormato(f"el flujo no es una cadena que recorra todas las etapas: "
                             f"quedan por fuera {fuera}")
    return orden


def _caso_docente(datos: dict, origen: str) -> Caso:
    params = datos["parametros"]
    if not isinstance(params, dict):
        raise ErrorDeFormato("'parametros' debe ser un objeto JSON")
    variante_conjunta = params.get("variante") == "presupuesto_conjunto"
    variante_paralelo = params.get("variante") == "paralelo_sin_cruce"
    if variante_conjunta:
        if "presupuesto_conjunto_aceleracion_y_auditoria" not in params:
            raise ErrorDeFormato(
                "'parametros' debe tener 'presupuesto_conjunto_aceleracion_y_auditoria'"
            )
        presupuesto_conjunto = _entero(
            params["presupuesto_conjunto_aceleracion_y_auditoria"],
            "parametros.presupuesto_conjunto_aceleracion_y_auditoria",
        )
        if presupuesto_conjunto < 0:
            raise ErrorDeFormato(
                f"el presupuesto conjunto debe ser >= 0, se recibió {presupuesto_conjunto}"
            )
        B = None
    else:
        if "presupuesto_aceleracion_B" not in params:
            raise ErrorDeFormato("'parametros' debe tener 'presupuesto_aceleracion_B'")
        B = _entero(params["presupuesto_aceleracion_B"], "parametros.presupuesto_aceleracion_B")
        if B < 0:
            raise ErrorDeFormato(f"el presupuesto debe ser >= 0, se recibió {B}")
        presupuesto_conjunto = None

    etapas_json = _lista(datos["etapas"], "etapas")
    if not etapas_json:
        raise ErrorDeFormato("'etapas' está vacía")
    por_id: dict[str, dict] = {}
    for k, e in enumerate(etapas_json, start=1):
        if not isinstance(e, dict) or "id" not in e:
            raise ErrorDeFormato(f"etapa {k}: debe ser un objeto con 'id'")
        eid = str(e["id"])
        if eid in por_id:
            raise ErrorDeFormato(f"etapa {k}: id repetido {eid!r}")
        por_id[eid] = e
    ids = list(por_id)

    if "numero_etapas" in params:
        n_decl = _entero(params["numero_etapas"], "parametros.numero_etapas")
        if n_decl != len(ids):
            raise ErrorDeFormato(f"parametros.numero_etapas = {n_decl}, pero hay {len(ids)} etapas")

    if variante_paralelo:
        if B is None:
            raise ErrorDeFormato("la variante paralelo_sin_cruce requiere presupuesto_aceleracion_B")
        if "flujo" not in datos:
            raise ErrorDeFormato("la variante paralelo_sin_cruce requiere el campo 'flujo'")
        flujo = _lista(datos["flujo"], "flujo")
        dependencias: list[tuple[str, str]] = []
        conocidas = set(ids)
        for k, arista in enumerate(flujo, start=1):
            if not isinstance(arista, dict) or "origen" not in arista or "destino" not in arista:
                raise ErrorDeFormato(f"flujo {k}: use {{'origen', 'destino'}}")
            origen_arista, destino_arista = str(arista["origen"]), str(arista["destino"])
            if origen_arista not in conocidas or destino_arista not in conocidas:
                raise ErrorDeFormato(
                    f"flujo {k}: etapa desconocida en {origen_arista!r} -> {destino_arista!r}"
                )
            dependencias.append((origen_arista, destino_arista))

        etapas_paralelas: list[Etapa] = []
        for eid in ids:
            e = por_id[eid]
            for campo in ("duracion_normal", "costo_aceleracion", "reduccion_tiempo_si_acelera"):
                if campo not in e:
                    raise ErrorDeFormato(f"etapa {eid}: falta '{campo}'")
            etapa = _etapa(
                e["duracion_normal"], e["costo_aceleracion"],
                e["reduccion_tiempo_si_acelera"], eid, f"etapa {eid}",
            )
            if any(
                isinstance(valor, float) and not math.isfinite(valor)
                for valor in (etapa.t, etapa.d)
            ):
                raise ErrorDeFormato(f"etapa {eid}: duración y reducción deben ser finitas")
            etapas_paralelas.append(etapa)

        instancia_paralelo = InstanciaParalelo(
            etapas=etapas_paralelas,
            dependencias=dependencias,
            presupuesto=B,
        )
        try:
            orden = orden_topologico(instancia_paralelo)
        except ErrorInstanciaParalelo as e:
            raise ErrorDeFormato(str(e)) from e
        notas = [
            "Variante 3: proyecto modelado como DAG; la duración se calcula con ruta crítica",
            f"orden topológico: {' -> '.join(orden)}",
            "hipótesis del equipo: duraciones aditivas, ejecución paralela según precedencias "
            "y sin restricciones adicionales de recursos compartidos",
            "los datos de auditoría presentes en el JSON no se usan en esta variante",
        ]
        caso_id = str(datos.get("id") or Path(origen).stem or "caso")
        return Caso(
            id=caso_id,
            aceleracion=None,
            auditoria=None,
            origen=origen,
            formato="docente",
            notas=notas,
            variante="paralelo_sin_cruce",
            instancia_paralelo=instancia_paralelo,
        )

    tiene_costos_auditoria = [
        "costo_auditoria" in por_id[eid] for eid in ids
    ]
    variante_ponderada = params.get("variante") == "auditoria_ponderada"
    requiere_costos_auditoria = variante_ponderada or variante_conjunta
    if (requiere_costos_auditoria or any(tiene_costos_auditoria)) and not all(tiene_costos_auditoria):
        faltantes = [eid for eid in ids if "costo_auditoria" not in por_id[eid]]
        raise ErrorDeFormato(
            f"falta 'costo_auditoria' en las etapas {faltantes}; "
            "se requiere un costo por interacción"
        )
    costos_auditoria = None
    if all(tiene_costos_auditoria):
        if variante_conjunta:
            costos_auditoria = [
                _entero(
                    _costo_auditoria(
                        por_id[eid]["costo_auditoria"], f"etapa {eid}: costo_auditoria"
                    ),
                    f"etapa {eid}: costo_auditoria",
                )
                for eid in ids
            ]
        else:
            costos_auditoria = [
                _costo_auditoria(por_id[eid]["costo_auditoria"], f"etapa {eid}: costo_auditoria")
                for eid in ids
            ]

    flujo = _lista(datos.get("flujo", []), "flujo")
    if not flujo and len(ids) > 1:
        raise ErrorDeFormato("falta 'flujo': no se puede saber el orden de la cadena")
    orden = _orden_de_la_cadena(ids, flujo)

    notas = [f"formato docente: etapas ordenadas según el flujo {' -> '.join(orden)}"]
    if orden != ids:
        notas.append("el archivo lista las etapas en otro orden; se usa el orden del flujo")

    etapas: list[Etapa] = []
    for eid in orden:
        e = por_id[eid]
        for campo in ("duracion_normal", "costo_aceleracion", "reduccion_tiempo_si_acelera"):
            if campo not in e:
                raise ErrorDeFormato(f"etapa {eid}: falta '{campo}'")
        etapas.append(_etapa(e["duracion_normal"], e["costo_aceleracion"],
                             e["reduccion_tiempo_si_acelera"], eid, f"etapa {eid}"))
    acel = InstanciaAceleracion(etapas=etapas, presupuesto=B) if B is not None else None

    aud = None
    instancia_conjunta = None
    if variante_conjunta and "categorias_riesgo" not in datos:
        raise ErrorDeFormato("la variante de presupuesto conjunto requiere 'categorias_riesgo'")
    if "categorias_riesgo" in datos:
        cats_json = _lista(datos["categorias_riesgo"], "categorias_riesgo")
        nombres = []
        importancias: list[int] | None = None
        importancia_omitida = False
        tiene_importancias: list[bool] = []
        for k, cat in enumerate(cats_json, start=1):
            if not isinstance(cat, dict) or "id" not in cat:
                raise ErrorDeFormato(f"categoría de riesgo {k}: debe ser un objeto con 'id'")
            nombres.append(str(cat["id"]))
            tiene_importancias.append("importancia" in cat)
        if variante_ponderada:
            if any(tiene_importancias) and not all(tiene_importancias):
                faltantes = [
                    nombres[k] for k, presente in enumerate(tiene_importancias) if not presente
                ]
                raise ErrorDeFormato(
                    f"falta 'importancia' en las categorías de riesgo {faltantes}"
                )
            if all(tiene_importancias) and tiene_importancias:
                importancias = []
                for nombre, cat in zip(nombres, cats_json):
                    importancia = cat["importancia"]
                    if (isinstance(importancia, bool) or not isinstance(importancia, int)
                            or importancia <= 0):
                        raise ErrorDeFormato(
                            f"categoría {nombre}: 'importancia' debe ser un entero positivo"
                        )
                    importancias.append(importancia)
            else:
                importancia_omitida = True
        if len(set(nombres)) != len(nombres):
            raise ErrorDeFormato("hay ids de categorías de riesgo repetidos")
        if "numero_categorias_riesgo" in params:
            r_decl = _entero(params["numero_categorias_riesgo"], "parametros.numero_categorias_riesgo")
            if r_decl != len(nombres):
                raise ErrorDeFormato(f"parametros.numero_categorias_riesgo = {r_decl}, "
                                     f"pero hay {len(nombres)} categorías")
        indice = {nombre: k for k, nombre in enumerate(nombres)}
        conjuntos = []
        parcial_no_contenida = []
        for eid in orden:
            e = por_id[eid]
            cubre = _lista(e.get("riesgos_cubiertos_auditoria_completa", []),
                           f"etapa {eid}: riesgos_cubiertos_auditoria_completa")
            for x in cubre:
                if str(x) not in indice:
                    raise ErrorDeFormato(f"etapa {eid}: categoría de riesgo desconocida {x!r}")
            completa = {str(x) for x in cubre}
            for v in e.get("variaciones_auditoria", []) or []:
                if isinstance(v, dict) and not {str(x) for x in v.get("riesgos_cubiertos", [])} <= completa:
                    parcial_no_contenida.append(f"{eid}/{v.get('id')}")
            conjuntos.append(frozenset(indice[x] for x in completa))
        instancia_auditoria = InstanciaAuditoria(
            categorias=nombres,
            interacciones=conjuntos,
            nombres_interacciones=list(orden),
            costos_interacciones=(
                [costos_auditoria[ids.index(eid)] for eid in orden]
                if costos_auditoria is not None else None
            ),
            importancias_categorias=importancias,
        )
        if variante_conjunta:
            if presupuesto_conjunto is None:
                raise ErrorDeFormato("falta un presupuesto conjunto válido")
            instancia_conjunta = InstanciaPresupuestoConjunto(
                etapas=etapas,
                auditoria=instancia_auditoria,
                presupuesto=presupuesto_conjunto,
            )
            notas.append(
                "Variante 2: independencia de auditoría y aceleración adoptada como hipótesis "
                "de modelado del equipo; no es una regla oficial confirmada"
            )
        else:
            aud = instancia_auditoria
            notas.append("auditoría: cada etapa es una interacción candidata con la cobertura de "
                         "'riesgos_cubiertos_auditoria_completa'; para minimizar el número de "
                         "auditorías la completa domina a las demás variaciones")
            if importancia_omitida:
                notas.append(
                    "no se especifican importancias; por compatibilidad se asigna importancia "
                    "1 a cada categoría"
                )
        if parcial_no_contenida:
            notas.append("AVISO: estas variaciones cubren riesgos que la auditoría completa no "
                         f"cubre: {parcial_no_contenida}")

    no_usados = []
    if "presupuesto_conjunto_aceleracion_y_auditoria" in params and not variante_conjunta:
        no_usados.append("parametros.presupuesto_conjunto_aceleracion_y_auditoria = "
                         f"{params['presupuesto_conjunto_aceleracion_y_auditoria']}")
    if (not variante_ponderada and any(
        isinstance(c, dict) and "importancia" in c
        for c in datos.get("categorias_riesgo", []) or []
    )):
        no_usados.append("categorias_riesgo[].importancia")
    if any("variaciones_auditoria" in e for e in por_id.values()):
        no_usados.append("etapas[].variaciones_auditoria (costos de auditoría parcial y completa)")
    if no_usados:
        notas.append("campos no usados en esta versión (corresponden a las variantes): "
                     + "; ".join(no_usados))

    caso_id = str(datos.get("id") or Path(origen).stem or "caso")
    return Caso(id=caso_id, aceleracion=acel, auditoria=aud, origen=origen,
                formato="docente", notas=notas,
                variante=str(params["variante"]) if "variante" in params else None,
                instancia_conjunta=instancia_conjunta)


# ---------------------------------------------------------------- entrada común

def caso_desde_dict(datos: dict, origen: str = "") -> Caso:
    if not isinstance(datos, dict):
        raise ErrorDeFormato("el caso debe ser un objeto JSON")
    if es_formato_docente(datos):
        return _caso_docente(datos, origen)
    if "aceleracion" not in datos and "auditoria" not in datos:
        raise ErrorDeFormato("el caso no tiene 'aceleracion' ni 'auditoria'")
    caso_id = str(datos.get("id") or Path(origen).stem or "caso")
    acel = _leer_aceleracion(datos["aceleracion"]) if datos.get("aceleracion") else None
    aud = _leer_auditoria(datos["auditoria"]) if datos.get("auditoria") else None
    return Caso(id=caso_id, aceleracion=acel, auditoria=aud, origen=origen)


def cargar_caso(ruta: str | Path) -> Caso:
    ruta = Path(ruta)
    try:
        # utf-8-sig acepta archivos con BOM (p. ej. guardados con el Bloc de notas)
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as e:
        raise ErrorDeFormato(f"el archivo no está en UTF-8: {e}") from e
    except json.JSONDecodeError as e:
        raise ErrorDeFormato(f"JSON inválido: {e}") from e
    # Ruta con "/" en cualquier sistema operativo, para que las evidencias coincidan
    return caso_desde_dict(datos, origen=ruta.as_posix())


def listar_casos(rutas: list[str | Path]) -> list[Path]:
    """Expande carpetas a sus archivos .json (en orden alfabético)."""
    archivos: list[Path] = []
    for r in rutas:
        p = Path(r)
        if p.is_dir():
            archivos.extend(sorted(p.glob("*.json")))
        else:
            archivos.append(p)
    return archivos
