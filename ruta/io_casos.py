"""Lectura y validación de casos de prueba en formato JSON.

Este es el ÚNICO módulo que conoce el formato de archivo. Si los casos de la
docente llegan en otro formato, basta con agregar un lector aquí sin tocar la
lógica de los algoritmos. `caso_desde_dict` detecta el formato de cada archivo:

1. Formato de la docente (reconocido por los campos "parametros" y "etapas"),
   el de los casos entregados por el monitor:

{
  "parametros": {"variante": "...", "numero_etapas": 20, "presupuesto_aceleracion_B": 72,
                 "presupuesto_conjunto_aceleracion_y_auditoria": 100,
                 "numero_categorias_riesgo": 12},
  "flujo": [ {"origen": "E01", "destino": "E02"}, ... ],
  "categorias_riesgo": [ {"id": "R01", "categoria": "sesgo", "importancia": 4}, ... ],
  "etapas": [ {"id": "E01", "duracion_normal": 18, "costo_aceleracion": 7,
               "reduccion_tiempo_si_acelera": 5, "costo_auditoria": 6,
               "riesgos_cubiertos_auditoria_completa": ["R01", "R02"],
               "variaciones_auditoria": [{"id": "parcial", "costo": 3,
                                          "riesgos_cubiertos": ["R01"]}, ...]}, ... ]
}

   El flujo puede ser una cadena (solución base) o un grafo acíclico dirigido
   (variante de etapas en paralelo); las etapas se ordenan según la cadena o
   según un orden topológico. Cada etapa es una interacción candidata para la
   auditoría con la cobertura de su auditoría completa (solución base). Para la
   variante ponderada, cada auditoría completa y cada variación distinta de
   ella es una candidata con su costo. `presupuesto_aceleracion_B` puede faltar
   si el caso trae el presupuesto conjunto (variante 2).

2. Formato propio del proyecto (ver README para ejemplos completos):

{
  "id": "caso_01",
  "presupuesto_conjunto": 30,            # opcional (variante 2)
  "aceleracion": {
    "presupuesto": 6,                    # opcional si hay presupuesto conjunto
    "etapas": [ {"t": 5, "c": 3, "d": 2}, [8, 4, 5], ... ],
    "aristas": [ [1, 2], [1, 3], ... ]   # opcional (variante 3); sin aristas es una cadena
  },
  "auditoria": {
    "categorias": 5,                     # o una lista de nombres ["sesgo", ...]
    "importancias": [1, 2, 1, 1, 3],     # opcional (variante 1)
    "interacciones": [ [1, 2, 3], {"id": "I2", "cubre": [3, 4], "costo": 2}, ... ]
  }
}

Cualquiera de las dos partes puede omitirse.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .grafo import FlujoConCiclo, orden_topologico
from .modelos import Caso, Etapa, InstanciaAceleracion, InstanciaAuditoria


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


def _entero_no_negativo(valor: Any, campo: str) -> int:
    v = _entero(valor, campo)
    if v < 0:
        raise ErrorDeFormato(f"{campo} debe ser >= 0, se recibió {v}")
    return v


def _importancia(valor: Any, campo: str) -> int:
    v = _entero(valor, campo)
    if v < 1:
        raise ErrorDeFormato(f"{campo} debe ser un entero >= 1, se recibió {v}")
    return v


def _numero(valor: Any, campo: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErrorDeFormato(f"{campo} debe ser numérico, se recibió {valor!r}")
    return valor


def _lista(valor: Any, campo: str) -> list:
    if not isinstance(valor, list):
        raise ErrorDeFormato(f"{campo} debe ser una lista, se recibió {valor!r}")
    return valor


def _leer_aceleracion(datos: dict, presupuesto_opcional: bool = False) -> InstanciaAceleracion:
    if not isinstance(datos, dict):
        raise ErrorDeFormato("'aceleracion' debe ser un objeto JSON")
    if "etapas" not in datos or ("presupuesto" not in datos and not presupuesto_opcional):
        raise ErrorDeFormato("'aceleracion' debe tener 'presupuesto' y 'etapas'")
    B = _entero(datos.get("presupuesto", 0), "presupuesto")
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
    aristas = None
    if datos.get("aristas") is not None:
        nombres = {e.nombre: k for k, e in enumerate(etapas) if e.nombre}

        def a_indice(x: Any, k: int) -> int:
            if isinstance(x, str) and x in nombres:
                return nombres[x]
            i = _entero(x, f"arista {k}")
            if not 1 <= i <= len(etapas):
                raise ErrorDeFormato(f"arista {k}: etapa {x!r} fuera de 1..{len(etapas)}")
            return i - 1

        pares = []
        for k, a in enumerate(_lista(datos["aristas"], "aristas"), start=1):
            if not isinstance(a, (list, tuple)) or len(a) != 2:
                raise ErrorDeFormato(f"arista {k}: use [origen, destino]")
            pares.append((a_indice(a[0], k), a_indice(a[1], k)))
        aristas = _validar_dag(len(etapas), pares, [e.nombre or str(k + 1) for k, e in enumerate(etapas)])
    return InstanciaAceleracion(etapas=etapas, presupuesto=B, aristas=aristas)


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


def _leer_auditoria(datos: dict) -> tuple[InstanciaAuditoria, InstanciaAuditoria | None]:
    """Devuelve (instancia base, instancia ponderada o None si no hay costos ni importancias)."""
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
    costos: list[int] = []
    hay_costos = False
    for j, s in enumerate(datos["interacciones"], start=1):
        if isinstance(s, dict):
            nombres_int.append(str(s.get("id", j)))
            elementos = s.get("cubre", [])
            if "costo" in s:
                hay_costos = True
            costos.append(_entero_no_negativo(s.get("costo", 1), f"interacción {j}: costo"))
        else:
            nombres_int.append(str(j))
            elementos = s
            costos.append(1)
        if not isinstance(elementos, list):
            raise ErrorDeFormato(f"interacción {j}: la cobertura debe ser una lista")
        conjuntos.append(frozenset(a_indice(x, j) for x in elementos))
    importancias = []
    if datos.get("importancias") is not None:
        lista = _lista(datos["importancias"], "importancias")
        if len(lista) != len(nombres):
            raise ErrorDeFormato(f"'importancias' tiene {len(lista)} valores y hay {len(nombres)} categorías")
        importancias = [_importancia(w, f"importancia {k + 1}") for k, w in enumerate(lista)]
    base = InstanciaAuditoria(categorias=nombres, interacciones=conjuntos,
                              nombres_interacciones=nombres_int)
    ponderada = None
    if hay_costos or importancias:
        ponderada = InstanciaAuditoria(categorias=nombres, interacciones=conjuntos,
                                       nombres_interacciones=list(nombres_int),
                                       costos=costos, importancias=importancias)
    return base, ponderada


# ---------------------------------------------------------------- flujo

def _validar_dag(n: int, pares: list[tuple[int, int]], nombres: list[str]) -> list[tuple[int, int]]:
    """Rechaza bucles, aristas repetidas y ciclos; devuelve las aristas."""
    vistas = set()
    for u, v in pares:
        if u == v:
            raise ErrorDeFormato(f"flujo: la etapa {nombres[u]} apunta a sí misma")
        if (u, v) in vistas:
            raise ErrorDeFormato(f"flujo: la arista {nombres[u]} -> {nombres[v]} está repetida")
        vistas.add((u, v))
    try:
        orden_topologico(n, pares)
    except FlujoConCiclo as e:
        raise ErrorDeFormato(f"el flujo no es acíclico: {e}") from e
    return list(pares)


def _es_cadena(ids: list[str], pares: list[tuple[str, str]]) -> bool:
    """True si las aristas forman una cadena simple que recorre todas las etapas."""
    sucesor, predecesor = {}, {}
    for o, d in pares:
        if o in sucesor or d in predecesor:
            return False
        sucesor[o], predecesor[d] = d, o
    iniciales = [e for e in ids if e not in predecesor]
    if len(iniciales) != 1:
        return False
    orden = [iniciales[0]]
    while orden[-1] in sucesor and len(orden) <= len(ids):
        orden.append(sucesor[orden[-1]])
    return len(orden) == len(ids)


def _orden_del_flujo(ids: list[str], flujo: list) -> tuple[list[str], list[tuple[int, int]] | None]:
    """Devuelve (etapas en orden, aristas con índices de ese orden o None si es una cadena).

    Si el flujo es una cadena simple que recorre todas las etapas, las etapas
    quedan en el orden de la cadena (solución base). Si no, se exige un grafo
    acíclico dirigido (variante de etapas en paralelo) y las etapas quedan en
    orden topológico (Kahn, desempates por el orden del archivo).
    """
    conocidas = set(ids)
    pares: list[tuple[str, str]] = []
    for k, arista in enumerate(flujo, start=1):
        if not isinstance(arista, dict) or "origen" not in arista or "destino" not in arista:
            raise ErrorDeFormato(f"flujo {k}: use {{'origen', 'destino'}}")
        o, d = str(arista["origen"]), str(arista["destino"])
        for extremo in (o, d):
            if extremo not in conocidas:
                raise ErrorDeFormato(f"flujo {k}: etapa desconocida {extremo!r}")
        if o == d:
            raise ErrorDeFormato(f"flujo {k}: la etapa {o} apunta a sí misma")
        pares.append((o, d))

    if _es_cadena(ids, pares):
        sucesor = dict(pares)
        destinos = set(sucesor.values())
        orden = [next(e for e in ids if e not in destinos)]
        while orden[-1] in sucesor:
            orden.append(sucesor[orden[-1]])
        return orden, None

    pos = {e: k for k, e in enumerate(ids)}
    indices = [(pos[o], pos[d]) for o, d in pares]
    _validar_dag(len(ids), indices, ids)
    topo = orden_topologico(len(ids), indices)
    orden = [ids[k] for k in topo]
    nuevo = {e: k for k, e in enumerate(orden)}
    return orden, [(nuevo[o], nuevo[d]) for o, d in pares]


# ---------------------------------------------------------------- formato docente

def es_formato_docente(datos: Any) -> bool:
    return isinstance(datos, dict) and "parametros" in datos and "etapas" in datos


def _cubre(lista: Any, campo: str, indice: dict[str, int]) -> frozenset[int]:
    for x in _lista(lista, campo):
        if str(x) not in indice:
            raise ErrorDeFormato(f"{campo}: categoría de riesgo desconocida {x!r}")
    return frozenset(indice[str(x)] for x in lista)


def _auditoria_docente(datos: dict, params: dict, orden: list[str], por_id: dict[str, dict],
                       notas: list[str]) -> tuple[InstanciaAuditoria, InstanciaAuditoria | None]:
    cats_json = _lista(datos["categorias_riesgo"], "categorias_riesgo")
    nombres, importancias = [], []
    for k, cat in enumerate(cats_json, start=1):
        if not isinstance(cat, dict) or "id" not in cat:
            raise ErrorDeFormato(f"categoría de riesgo {k}: debe ser un objeto con 'id'")
        nombres.append(str(cat["id"]))
        importancias.append(_importancia(cat.get("importancia", 1), f"categoría {cat['id']}: importancia"))
    if len(set(nombres)) != len(nombres):
        raise ErrorDeFormato("hay ids de categorías de riesgo repetidos")
    if "numero_categorias_riesgo" in params:
        r_decl = _entero(params["numero_categorias_riesgo"], "parametros.numero_categorias_riesgo")
        if r_decl != len(nombres):
            raise ErrorDeFormato(f"parametros.numero_categorias_riesgo = {r_decl}, "
                                 f"pero hay {len(nombres)} categorías")
    indice = {nombre: k for k, nombre in enumerate(nombres)}

    # Solución base: una candidata por etapa, con la cobertura de la auditoría completa
    completas = [_cubre(por_id[eid].get("riesgos_cubiertos_auditoria_completa", []),
                        f"etapa {eid}: riesgos_cubiertos_auditoria_completa", indice) for eid in orden]
    base = InstanciaAuditoria(categorias=nombres, interacciones=completas, nombres_interacciones=list(orden))
    notas.append("auditoría (base): cada etapa es una interacción candidata con la cobertura de "
                 "'riesgos_cubiertos_auditoria_completa'; para minimizar el número de "
                 "auditorías la completa domina a las demás variaciones")

    # Variante ponderada: la auditoría completa y cada variación distinta, con su costo
    conjuntos, nombres_int, costos = [], [], []
    hay_costos, sin_costo, no_contenidas = False, [], []
    for eid, completa in zip(orden, completas):
        e = por_id[eid]
        variaciones = []
        for k, v in enumerate(_lista(e.get("variaciones_auditoria", []) or [],
                                     f"etapa {eid}: variaciones_auditoria"), start=1):
            if not isinstance(v, dict):
                raise ErrorDeFormato(f"etapa {eid}: la variación {k} debe ser un objeto")
            vid = str(v.get("id", k))
            cubre = _cubre(v.get("riesgos_cubiertos", []), f"etapa {eid}/{vid}: riesgos_cubiertos", indice)
            if "costo" not in v:
                raise ErrorDeFormato(f"etapa {eid}/{vid}: falta 'costo'")
            variaciones.append((vid, cubre, _entero_no_negativo(v["costo"], f"etapa {eid}/{vid}: costo")))
            if not cubre <= completa:
                no_contenidas.append(f"{eid}/{vid}")
        if "costo_auditoria" in e:
            costo = _entero_no_negativo(e["costo_auditoria"], f"etapa {eid}: costo_auditoria")
        else:
            igual = [c for vid, cubre, c in variaciones if vid == "completa"] or \
                    [c for vid, cubre, c in variaciones if cubre == completa]
            costo = igual[0] if igual else None
        hay_costos = hay_costos or costo is not None or bool(variaciones)
        if costo is None:
            sin_costo.append(eid)
            costo = 1
        candidatas = [(eid, completa, costo)]
        for vid, cubre, c in variaciones:
            if all(cubre != cc or c != ca for _, cc, ca in candidatas):
                candidatas.append((f"{eid}:{vid}", cubre, c))
        for nombre, cubre, c in candidatas:
            nombres_int.append(nombre)
            conjuntos.append(cubre)
            costos.append(c)

    if no_contenidas:
        notas.append("AVISO: estas variaciones cubren riesgos que la auditoría completa no "
                     f"cubre: {no_contenidas}")
    ponderada = InstanciaAuditoria(categorias=nombres, interacciones=conjuntos,
                                   nombres_interacciones=nombres_int, costos=costos,
                                   importancias=importancias)
    if not hay_costos or (not ponderada.ponderada and ponderada.n == base.n):
        # Todos los costos e importancias valen 1: la variante ponderada es la base
        return base, None
    notas.append(f"auditoría ponderada: {len(conjuntos)} candidatas (la auditoría completa de cada "
                 "etapa con 'costo_auditoria' y cada variación con costo o cobertura distinta, "
                 "con nombre 'etapa:variación'); importancias de 'categorias_riesgo[].importancia'")
    if sin_costo:
        notas.append(f"AVISO: sin costo de auditoría completa en {sin_costo}; se usa costo 1")
    return base, ponderada


def _caso_docente(datos: dict, origen: str) -> Caso:
    params = datos["parametros"]
    if not isinstance(params, dict):
        raise ErrorDeFormato("'parametros' debe ser un objeto JSON")
    clave_conjunto = "presupuesto_conjunto_aceleracion_y_auditoria"
    if "presupuesto_aceleracion_B" not in params and clave_conjunto not in params:
        raise ErrorDeFormato(f"'parametros' debe tener 'presupuesto_aceleracion_B' o '{clave_conjunto}'")
    B = None
    if "presupuesto_aceleracion_B" in params:
        B = _entero_no_negativo(params["presupuesto_aceleracion_B"], "parametros.presupuesto_aceleracion_B")
    conjunto = None
    if clave_conjunto in params:
        conjunto = _entero_no_negativo(params[clave_conjunto], f"parametros.{clave_conjunto}")
    variante = str(params["variante"]) if params.get("variante") is not None else None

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

    flujo = _lista(datos.get("flujo", []), "flujo")
    if not flujo and len(ids) > 1:
        raise ErrorDeFormato("falta 'flujo': no se puede saber el orden de las etapas")
    orden, aristas = _orden_del_flujo(ids, flujo)

    notas = []
    if variante:
        notas.append(f"variante declarada: {variante}")
    if aristas is None:
        notas.append(f"formato docente: etapas ordenadas según el flujo {' -> '.join(orden)}")
    else:
        notas.append(f"formato docente: el flujo es un grafo acíclico dirigido con {len(aristas)} "
                     f"aristas (etapas en paralelo); orden topológico {', '.join(orden)}")
    if orden != ids:
        notas.append("el archivo lista las etapas en otro orden; se usa el orden del flujo")

    etapas = []
    for eid in orden:
        e = por_id[eid]
        for campo in ("duracion_normal", "costo_aceleracion", "reduccion_tiempo_si_acelera"):
            if campo not in e:
                raise ErrorDeFormato(f"etapa {eid}: falta '{campo}'")
        etapas.append(_etapa(e["duracion_normal"], e["costo_aceleracion"],
                             e["reduccion_tiempo_si_acelera"], eid, f"etapa {eid}"))
    flujo_inst = InstanciaAceleracion(etapas=etapas, presupuesto=B if B is not None else 0, aristas=aristas)
    acel = flujo_inst if B is not None else None
    if B is None:
        notas.append("sin 'presupuesto_aceleracion_B': la aceleración solo se decide con el presupuesto conjunto")

    aud = pond = None
    if "categorias_riesgo" in datos:
        aud, pond = _auditoria_docente(datos, params, orden, por_id, notas)
    if conjunto is not None and aud is None:
        raise ErrorDeFormato("el presupuesto conjunto exige 'categorias_riesgo' para la auditoría")

    caso_id = str(datos.get("id") or datos.get("caso") or Path(origen).stem or "caso")
    return Caso(id=caso_id, aceleracion=acel, auditoria=aud, origen=origen, formato="docente",
                notas=notas, variante=variante, auditoria_ponderada=pond,
                presupuesto_conjunto=conjunto, flujo=flujo_inst)


# ---------------------------------------------------------------- entrada común

def caso_desde_dict(datos: dict, origen: str = "") -> Caso:
    if not isinstance(datos, dict):
        raise ErrorDeFormato("el caso debe ser un objeto JSON")
    if es_formato_docente(datos):
        return _caso_docente(datos, origen)
    if "aceleracion" not in datos and "auditoria" not in datos:
        raise ErrorDeFormato("el caso no tiene 'aceleracion' ni 'auditoria'")
    caso_id = str(datos.get("id") or Path(origen).stem or "caso")
    conjunto = None
    if datos.get("presupuesto_conjunto") is not None:
        conjunto = _entero_no_negativo(datos["presupuesto_conjunto"], "presupuesto_conjunto")
        if not datos.get("aceleracion") or not datos.get("auditoria"):
            raise ErrorDeFormato("el presupuesto conjunto exige 'aceleracion' y 'auditoria'")
    flujo = acel = None
    if datos.get("aceleracion"):
        flujo = _leer_aceleracion(datos["aceleracion"], presupuesto_opcional=conjunto is not None)
        if isinstance(datos["aceleracion"], dict) and "presupuesto" in datos["aceleracion"]:
            acel = flujo
    aud = pond = None
    if datos.get("auditoria"):
        aud, pond = _leer_auditoria(datos["auditoria"])
    variante = str(datos["variante"]) if datos.get("variante") is not None else None
    return Caso(id=caso_id, aceleracion=acel, auditoria=aud, origen=origen, variante=variante,
                auditoria_ponderada=pond, presupuesto_conjunto=conjunto, flujo=flujo)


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
