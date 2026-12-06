# Proyecto Ruta — Solución base (ADA 2026-B, Grupo 3)

**Repositorio:** https://github.com/miguelfsociety/ada-2026b-g3-proyecto-ruta

**Integrantes:** Jeison Steven Franco y Miguel Angel Gómez Sánchez.

Solución base del Proyecto Ruta de Análisis y Diseño de Algoritmos:

- **Parte 1. Aceleración de la cadena bajo presupuesto.** Programación dinámica tipo Mochila 0/1, exacta, en Θ(n·B′) tiempo y memoria (B′ = mín(B, Σcᵢ)), con reconstrucción de las etapas aceleradas en Θ(n).
- **Parte 2. Cobertura mínima de auditoría.** Algoritmo voraz de Cobertura de Conjuntos en O(n·r·mín(n, r)), con garantía H(d) ≤ H_r veces el óptimo. Para verificar el voraz se calcula además el óptimo exacto con programación dinámica sobre subconjuntos de categorías (si r ≤ 16) o con fuerza bruta (si r > 16 y n ≤ 20).
- **G3, Variante 1. Cobertura ponderada por importancia.** Hipótesis de modelado del equipo (no confirmada por la profesora): se cubren todas las categorías, se minimiza el número de interacciones y el voraz maximiza la importancia todavía no cubierta. Su cota es H(d_w), no H_r. La implementación anterior de cobertura ponderada por costo se conserva como análisis separado.
- **G3, Variante 2. Presupuesto conjunto.** DP exacta por máscara de riesgos y presupuesto, maximizando la reducción total y reconstruyendo decisiones. Hipótesis de modelado del equipo (no confirmada oficialmente): auditar y acelerar una misma etapa son acciones independientes; si se eligen ambas, se suman los costos.
- **G3, Variante 3. Paralelismo sin cruces.** Enumeración exacta de las aceleraciones factibles y cálculo de ruta crítica del DAG en orden topológico. Minimiza la duración del proyecto, no la suma de las reducciones.

Por cada caso se reporta el resultado, el tiempo de ejecución y una traza: estados y decisiones de la programación dinámica, etapas aceleradas, costos y elecciones de la cobertura de auditoría.

**Versión del código: 0.2.0** (también en `ruta/__init__.py` y en cada archivo de resultados). Cambios respecto a la 0.1.0:

- Lectura del formato de los casos de la docente.
- Método exacto de auditoría por subconjuntos de categorías y opción `--max-r-exacta`.
- Identificadores de las etapas (E01, E02, …) en la salida.
- Evidencias del caso de prueba del monitor en `resultados_profesora/`.

## Requisitos

- Python 3.10 o superior. La solución base usa solo la biblioteca estándar.
- `pytest` 8.0 o superior para las pruebas (`requirements-dev.txt`).
- `matplotlib` 3.8 o superior, opcional y requerido solo para experimentos (`requirements-experimentos.txt`).

## Instalación en Windows (PowerShell)

```bash
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-experimentos.txt
```

El primer archivo instala las dependencias de desarrollo y pruebas; el segundo
añade Matplotlib para generar gráficas. Para ejecutar solo el CLI de casos no se
requieren paquetes externos.

## Uso rápido

Ejecutar los casos de ejemplo de `casos/` y guardar las evidencias en `resultados/`:

```powershell
.\.venv\Scripts\python.exe -m ruta.ejecutar casos --salida resultados
```

Ejecutar los casos de la docente de `casos_profesora/` (ya incluye el caso de prueba del monitor, `entrada_G3_mochila_20_nodos.json`):

```powershell
.\.venv\Scripts\python.exe -m ruta.ejecutar casos_profesora --salida resultados_profesora
```

Ejecutar el caso oficial de V3:

```powershell
.\.venv\Scripts\python.exe -m ruta.ejecutar g3\variante_3.json --salida resultados_g3
```

Para un caso nuevo de la docente basta con copiar su archivo en `casos_profesora/` y repetir el comando; no hay que modificar el código.

Para validar el alcance oficial confirmado (carpetas base y V1–V3; V4 excluida),
usa una carpeta de salida nueva:

```powershell
$salida = "resultados_validacion_$((Get-Date).ToString('yyyyMMdd-HHmmss'))"
.\.venv\Scripts\python.exe -m ruta.ejecutar casos casos_profesora g3\variante_1.json g3\variante_2.json g3\variante_3.json --salida $salida --repeticiones 5
```

### Opciones

| Opción | Valor por defecto | Descripción |
|---|---|---|
| `rutas` | `casos` | Archivos `.json` o carpetas con casos |
| `--salida` | `resultados` | Carpeta donde se escriben las evidencias |
| `--repeticiones` | `5` | Repeticiones para medir el tiempo (se reportan la mediana y el mínimo) |
| `--max-r-exacta` | `16` | r máximo para el óptimo exacto de auditoría por programación dinámica sobre categorías; `-1` lo desactiva |
| `--max-n-exacta` | `20` | n máximo para el óptimo exacto por fuerza bruta, que se usa si r supera el límite anterior; `-1` lo desactiva |

## Formatos de entrada

El programa detecta automáticamente el formato de cada archivo JSON.

### Formato de la docente

Se reconoce por los campos `parametros` y `etapas`:

| Campo | Uso |
|---|---|
| `parametros.presupuesto_aceleracion_B` | Presupuesto B de la Parte 1 (no se usa como presupuesto separado en la Variante 2) |
| `parametros.numero_etapas`, `numero_categorias_riesgo` | Se verifica que coincidan con el número de etapas y de categorías |
| `flujo` | Aristas `origen → destino`. Para las variantes secuenciales deben formar una cadena simple; para `paralelo_sin_cruce` se validan como DAG, se conservan las dependencias y se calcula un orden topológico |
| `etapas[].duracion_normal`, `costo_aceleracion`, `reduccion_tiempo_si_acelera` | tᵢ, cᵢ y dᵢ de cada etapa |
| `etapas[].costo_auditoria` | Costo no negativo y finito de auditar esa interacción; `auditoria_ponderada` lo sigue requiriendo para conservar el análisis separado por costo, aunque no sea el objetivo principal de V1. En V2, el costo debe ser entero por la DP indexada por presupuesto |
| `categorias_riesgo[].id` | Universo de categorías de la Parte 2 |
| `categorias_riesgo[].importancia` | En V1, entero positivo usado para ponderar la ganancia de categorías nuevas. Si falta en todas las categorías de un JSON antiguo, se usa 1 para cada una; si falta solo en algunas, se rechaza |
| `etapas[].riesgos_cubiertos_auditoria_completa` | Categorías que cubre cada etapa como interacción candidata. Para minimizar el número de auditorías, la auditoría completa domina a la parcial |
| `presupuesto_conjunto_aceleracion_y_auditoria` | Presupuesto total para costos de aceleración y auditoría en la Variante 2 |
| `etapas[].variaciones_auditoria` | No se usan como interacciones adicionales en esta versión |

Para V3 (`parametros.variante = "paralelo_sin_cruce"`), `presupuesto_aceleracion_B` es el presupuesto de aceleración. Las propiedades de auditoría que también aparecen en el JSON se ignoran: esta variante solo optimiza aceleraciones.

### Variante 1: cobertura ponderada por importancia

Se adopta como hipótesis del equipo, no como una definición confirmada por la profesora, que todas las categorías deben cubrirse y se minimiza el número de interacciones auditadas. Sean `w_e` las importancias enteras positivas y `R` las categorías aún no cubiertas. En cada paso se elige la interacción que maximiza:

\[
G(j)=\sum_{e\in S_j\cap R}w_e.
\]

Los empates se resuelven por el índice menor de interacción. Esta decisión pondera la ganancia voraz; no cambia el objetivo exacto de cobertura mínima. La DP existente sobre máscaras (`exacta_por_categorias`) sigue calculando ese óptimo por número de interacciones, sin minimizar costos monetarios.

Al expandir cada categoría `e` en `w_e` copias idénticas, la ganancia ponderada coincide con la cardinalidad nueva de la instancia expandida. Si `d_w = máx_j Σ_{e∈S_j} w_e`, la garantía clásica aplicada a esa instancia es:

\[
|A_{\mathrm{voraz}}|\leq H_{d_w}|A_{\mathrm{óptimo}}|,
\qquad H_q=\sum_{i=1}^{q}\frac{1}{i}.
\]

Es la garantía de Set Cover voraz con costos de conjuntos de [Chvátal (1979)](https://doi.org/10.1287/moor.4.3.233), aplicada a la instancia expandida con costo unitario por interacción.

No se anuncia una cota `H_r` para el algoritmo ponderado. El cálculo voraz directo cuesta `O(n·r²)` tiempo y `O(n+r)` espacio auxiliar. La DP de referencia cuesta `Θ(n·2ʳ)` tiempo y `Θ(2ʳ)` espacio; si excede el límite configurado, puede usarse la fuerza bruta acotada por `n ≤ 20`. El JSON oficial de V1 da importancia 1 a sus ocho categorías, por lo que no demuestra el comportamiento con importancias distintas.

### Variante 3: optimización sobre el DAG

Sea \(x_i \in \{0,1\}\) la decisión de acelerar la etapa \(i\), con duración efectiva \(t_i-d_i x_i\). Se busca:

\[
\min_x \; T(x) =
\max_{P\text{ ruta del DAG}}\sum_{i\in P}(t_i-d_i x_i),
\qquad
\sum_i c_i x_i \le B.
\]

La duración del proyecto es la duración de la ruta más larga, no la suma de todas las etapas. Se adopta el modelo estándar de duraciones aditivas, ejecución paralela permitida por las precedencias y ausencia de recursos compartidos u otras restricciones de planificación. Es una hipótesis técnica del equipo; el JSON aporta duraciones, costos, reducciones y dependencias, pero no especifica restricciones adicionales.

El algoritmo enumera los \(2^n\) subconjuntos, descarta los que exceden el presupuesto y evalúa cada combinación con un recorrido de ruta crítica sobre un orden topológico calculado una sola vez. Para cada selección se conserva la duración del proyecto; la ruta crítica y todas sus empatadas se reconstruyen para la solución elegida. El desempate es determinista: menor duración, menor costo y, finalmente, orden lexicográfico de los identificadores acelerados.

El tiempo es \(O(2^n(n+m))\), para \(n\) etapas y \(m\) dependencias; el espacio auxiliar es \(O(n+m)\), aparte de la salida explícita de rutas críticas empatadas, cuyo tamaño puede ser exponencial en DAG generales. Para las 10 etapas oficiales hay como máximo 1024 subconjuntos. No se reutiliza directamente la Mochila serial: maximizar la reducción total no equivale a minimizar la ruta más larga del DAG, y la ruta crítica puede cambiar después de acelerar.

### Formato propio

Cada caso puede traer una o las dos partes:

```json
{
  "id": "caso_01",
  "aceleracion": {
    "presupuesto": 6,
    "etapas": [
      {"t": 5, "c": 3, "d": 2},
      [8, 4, 5]
    ]
  },
  "auditoria": {
    "categorias": 5,
    "interacciones": [[1, 2, 3], [3, 4], [4, 5], [1, 5]]
  }
}
```

- **Etapas:** objeto `{"t", "c", "d"}` (con `"nombre"` opcional) o lista `[t, c, d]`. `t` es la duración normal, `c` el costo de acelerar y `d` la reducción.
- **Categorías:** un entero r (las categorías son 1..r) o una lista de nombres, por ejemplo `["sesgo", "privacidad"]`.
- **Interacciones:** lista de categorías que cubre cada una, o un objeto `{"id": "I1", "cubre": [...]}`.

En los dos formatos se verifica al leer que `c` y el presupuesto sean enteros ≥ 0 y que 0 ≤ d ≤ t. Antes del voraz se verifica que la unión de todas las interacciones cubra las r categorías. Un caso con errores se informa en pantalla y en `resumen.csv`, la ejecución continúa con los demás y el programa termina con código de salida 2.

## Salida

Por cada caso, en la carpeta de salida:

| Archivo | Contenido |
|---|---|
| `<id>.json` | Resultado, tiempos (todas las mediciones, mediana y mínimo), traza completa y metadatos: versión del código, formato de entrada, notas de lectura, fecha, versión de Python y plataforma |
| `<id>_traza.txt` | La misma información en texto legible: notas de lectura, tabla DP y matriz de decisiones (si la tabla tiene hasta 5000 celdas), reconstrucción paso a paso con el identificador de cada etapa, elecciones del voraz y verificación contra el óptimo, con el método exacto usado; para V3 incluye rutas críticas, decisiones y verificación presupuestaria |
| `resumen.csv` | Una fila por caso y parte: tamaño, resultado, tiempo y detalle |

Los tiempos se miden con `time.perf_counter`, solo sobre el algoritmo (sin lectura ni escritura de archivos) y sin registrar traza. Dependen de la máquina; en Windows el reloj tiene una resolución de 0,0001 ms.

## Generar casos sintéticos

```powershell
.\.venv\Scripts\python.exe -m ruta.generador --id caso_07 --n 30 --B 100 --interacciones 15 --categorias 25 --semilla 7 --salida casos
```

La misma semilla produce siempre el mismo caso.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Incluyen:

- la comparación de la programación dinámica contra fuerza bruta en 40 instancias aleatorias;
- la verificación de la cota H(d) del Set Cover clásico contra el óptimo exacto en otras 40;
- la comparación del óptimo por número de V1 contra enumeración independiente y casos sintéticos con importancias no uniformes;
- la comparación de los dos métodos exactos de auditoría entre sí en otras 40;
- la comparación de la DP de presupuesto conjunto contra enumeración exhaustiva en 30 instancias pequeñas;
- la carga y resolución del caso oficial G3 de presupuesto conjunto;
- la carga del DAG oficial V3, la ruta crítica, sus tres rutas y comparación de la enumeración con una referencia independiente en grafos pequeños;
- el caso del monitor (reducción 55, selección del voraz y óptimo de 4 auditorías);
- la lectura del formato de la docente (orden según el flujo, validación de DAG y rechazo de flujos inválidos);
- los ejemplos del informe y los errores de formato.

## Estructura del repositorio

```text
ada-2026b-g3-proyecto-ruta/
├── ruta/
│   ├── __init__.py          versión del código
│   ├── modelos.py           estructuras de datos de las instancias
│   ├── io_casos.py          lectura y validación de los dos formatos JSON (único módulo que conoce los formatos)
│   ├── aceleracion.py       Parte 1: programación dinámica y reconstrucción
│   ├── auditoria.py         Parte 2: factibilidad, voraz y métodos exactos
│   ├── presupuesto_conjunto.py Variante 2: DP conjunta y referencia exhaustiva
│   ├── paralelo.py          Variante 3: ruta crítica y enumeración exacta en DAG
│   ├── ejecutar.py          ejecución por línea de comandos, tiempos y trazas
│   └── generador.py         generador de casos sintéticos con semilla
├── casos/                   casos de ejemplo (formato propio)
├── resultados/              evidencias de los casos de ejemplo
├── casos_profesora/         casos de la docente (formato de la docente)
├── resultados_profesora/    evidencias de los casos de la docente
├── tests/                   pruebas automáticas
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

## Casos incluidos

| Caso | Propósito |
|---|---|
| `caso_01_formalizacion` | Ejemplos del informe; óptimos conocidos (D* = 15, auditoría mínima 2) |
| `caso_02_reducciones` | Instancias que producen las reducciones de NP-dureza del informe |
| `caso_03_voraz_no_optimo` | El voraz usa 3 auditorías y el óptimo 2; presupuesto que alcanza para todo |
| `caso_04` a `caso_06` | Sintéticos de tamaño creciente (semillas 1, 2 y 3) |
| `caso_07` | Sintético generado con el comando de ejemplo (n = 30, B = 100, r = 25, semilla 7) |
| `casos_profesora/entrada_G3_mochila_20_nodos` | Caso de prueba del monitor: 20 etapas, B = 72, 12 categorías de riesgo |

## Limitaciones

- La programación dinámica es pseudo-polinomial: su tabla tiene (n + 1)(B′ + 1) celdas. Por encima de 50 millones de celdas el programa se detiene con un mensaje en lugar de agotar la memoria.
- El voraz de auditoría no garantiza el óptimo, solo un factor H(d). El óptimo exacto solo se calcula si r ≤ 16 (costo 2ʳ) o n ≤ 20 (costo 2ⁿ).
- En V1, el voraz maximiza importancia nueva y usa la cota `H(d_w)` derivada por expansión de categorías en copias; no confundir esta hipótesis con la garantía `H(d) ≤ H_r` del Set Cover clásico. El algoritmo separado de costo por categoría nueva y su DP exacta de costo se conservan; su objetivo es minimizar costo monetario, no cantidad de auditorías.
- La DP conjunta de V2 procesa cuatro opciones por etapa (ninguna, auditar, acelerar, ambas) y cuesta O(n·B·2ʳ) tiempo y O(B·2ʳ) memoria para valores; guarda padres para reconstruir decisiones, con hasta O(n·B·2ʳ) espacio adicional. La referencia exhaustiva enumera 4ⁿ combinaciones y se limita a n ≤ 12.
- V3 calcula la ruta más larga del DAG en O(n+m) por subconjunto y enumera hasta 2ⁿ aceleraciones; para el archivo oficial son 1024. El resultado depende del modelo asumido de ejecución paralela sin recursos compartidos.
- Los empates se resuelven de forma fija: menor índice en el voraz y no acelerar en la programación dinámica. Otra regla puede producir una solución distinta con el mismo valor.
- La independencia entre auditoría y aceleración en V2 es una hipótesis del equipo adoptada para esta entrega, no una regla oficial confirmada. V3 soporta el DAG de la variante `paralelo_sin_cruce`; V4 y sus dependencias cruzadas aún no están implementadas.

## Evidencia experimental definitiva

Las corridas marcadas como definitivas están separadas de sus resultados
históricos. No sobrescribas esas carpetas al repetir una ejecución: usa un nombre
nuevo para `--salida`.

### Escalabilidad

La evidencia corregida está en `resultados_escalabilidad_v1_corregida/`: 325
mediciones (65 puntos, cinco repeticiones por punto), 65 resúmenes, configuración,
informe y 13 gráficas. V1 llama a `voraz_ponderada_por_importancia`, guarda las
importancias de cada instancia y verifica la cobertura explícitamente. Para generar
otra corrida en una carpeta nueva:

```powershell
$salida = "resultados_escalabilidad_$((Get-Date).ToString('yyyyMMdd-HHmmss'))"
.\.venv\Scripts\python.exe -m ruta.escalabilidad --salida $salida --semilla 20261206 --repeticiones 5
```

### Pruebas de estrés

La corrida completa vigente está en `resultados_estres_cierre_final/`: 72 puntos,
216 mediciones, tres repeticiones completas por punto, cero timeouts y cero
errores. Incluye CSV, configuración, informe y 28 PNG. Genera otra carpeta nueva
para repetirla:

```powershell
$salida = "resultados_estres_$((Get-Date).ToString('yyyyMMdd-HHmmss'))"
.\.venv\Scripts\python.exe -m ruta.pruebas_estres --salida $salida --semilla 20261206 --repeticiones 3 --timeout-seconds 86400
```

El timeout de 86400 s es un watchdog por punto; no se alcanzó en la corrida
completa. Hay además límites preventivos para los tamaños pseudo-polinomiales y
exponenciales. La memoria es pico de `tracemalloc`, no RSS. V2 no expone el número
real de estados alcanzados: se registra su cota superior, no un contador supuesto.
Las tendencias no demuestran formalmente complejidad asintótica.

En los CSV, `n` significa etapas para aceleración, V2 y V3, e interacciones
candidatas para auditorías clásica, exacta y V1; V2 asocia una interacción por
etapa. `r` es el número de categorías, `B` el presupuesto y `m` el número de
dependencias del DAG. La densidad de auditoría es la probabilidad de generación
antes de reparar categorías sin cobertura.

### Validación oficial

La corrida vigente está en `resultados_validacion_cierre/`: se procesaron los 11
casos confirmados (siete de `casos/`, uno de `casos_profesora/` y V1–V3), con cinco
repeticiones, cero errores y código de salida 0. Para repetirla, utiliza el comando
de validación oficial de la sección «Uso rápido» con una carpeta nueva.

## Resultados históricos y auxiliares

Se conservan para trazabilidad, pero no se deben mezclar con la evidencia definitiva:

- `resultados_experimentales/`: primera ronda de complejidad; su auditoría es la
  clásica, no valida V1 ponderada.
- `resultados_escalabilidad/`: ronda anterior a la corrección del registro
  explícito de cobertura e importancias de V1. La evidencia vigente es
  `resultados_escalabilidad_v1_corregida/`.
- `resultados_estres/`: corrida anterior con timeout de 10 s; 5 de sus 72 puntos
  son `PARCIAL`. Sus CSV e informe los distinguen y las gráficas señalan los puntos
  parciales; no citarla como corrida completa.
- `resultados_estres_cierre/`: intento que terminó con código 1 al finalizar las
  gráficas por un error de nombre de variable. Conserva CSV, pero carece de informe,
  configuración y gráficas completas; no es evidencia definitiva.
- `resultados_validacion_final/` y `resultados_validacion_oficiales/`: validaciones
  oficiales anteriores. La primera usó una repetición; la vigente con cinco está
  en `resultados_validacion_cierre/`.
- `resultados_validacion_integral/`: auxiliar; incluye un intento con V4, que no
  pertenece al alcance oficial confirmado.
- `resultados/`, `resultados_profesora/` y `resultados_revision/`: salidas de
  ejemplo o revisión, no son la validación oficial vigente.

## Registro de validación del cierre

Ejecuciones realizadas el 6 de diciembre de 2026 desde la raíz del repositorio con
`.venv\Scripts\python.exe`:

| Comando | Código | Resultado | Duración |
|---|---:|---|---:|
| `.\.venv\Scripts\python.exe -m ruta.escalabilidad --salida resultados_escalabilidad_v1_corregida --semilla 20261206 --repeticiones 5` | 0 | 325 mediciones, 65 puntos; V1 cubierta y ponderada. | No registrada con cronómetro externo. |
| `.\.venv\Scripts\python.exe -m ruta.pruebas_estres --salida resultados_estres --semilla 20261206 --repeticiones 3 --timeout-seconds 10` | 0 | 214 registros; 5 puntos parciales por timeout. No es corrida completa. | No registrada con cronómetro externo. |
| `.\.venv\Scripts\python.exe -m ruta.pruebas_estres --salida resultados_estres_cierre --semilla 20261206 --repeticiones 3 --timeout-seconds 86400` | 1 | Falló al generar las gráficas por `NameError` en el argumento de repeticiones; los CSV se conservaron. | 189,081 s. |
| `.\.venv\Scripts\python.exe -m ruta.pruebas_estres --salida resultados_estres_cierre_final --semilla 20261206 --repeticiones 3 --timeout-seconds 86400` | 0 | 72 puntos, 216/216 repeticiones, 0 timeouts y 0 errores. | 188,627 s. |
| `.\.venv\Scripts\python.exe -m ruta.ejecutar casos casos_profesora g3\variante_1.json g3\variante_2.json g3\variante_3.json --salida resultados_validacion_cierre --repeticiones 5` | 0 | 11 casos, 20 filas de resumen, 0 errores; cada parte medida tiene 5 repeticiones. | 1,252 s. |
| `.\.venv\Scripts\python.exe -m pytest -q` | 0 | 294 aprobadas, 0 fallidas. | 1,815 s de pared (1,40 s reportados por pytest). |
| `git diff --check` | 0 | Sin errores de whitespace. | — |

La duración de las dos primeras corridas no quedó registrada por un cronómetro
externo; no se infiere ni se inventa. Las configuraciones, fechas, semillas y
repeticiones se conservan en las carpetas de resultados.

## Clasificación para la entrega

**A. Proyecto:** todos los módulos de `ruta/`; `tests/test_solucion_base.py`;
`casos/caso_01_formalizacion.json`, `casos/caso_02_reducciones.json`,
`casos/caso_03_voraz_no_optimo.json`, `casos/caso_04_sintetico.json`,
`casos/caso_05_sintetico.json`, `casos/caso_06_sintetico.json`,
`casos/caso_07.json`; `casos_profesora/entrada_G3_mochila_20_nodos.json`;
`g3/variante_1.json`, `g3/variante_2.json`, `g3/variante_3.json`; este README,
`.gitignore` y `requirements.txt`, `requirements-dev.txt`,
`requirements-experimentos.txt`. V4 no está confirmada y se excluye del alcance.

**B. Evidencia experimental vigente:** `resultados_escalabilidad_v1_corregida/`,
`resultados_estres_cierre_final/` y `resultados_validacion_cierre/`. La carpeta
`resultados_validacion_final/` sigue siendo evidencia previa de 11 casos, pero con
una repetición; para la corrida más reciente utiliza `resultados_validacion_cierre/`.

**C. Históricos y auxiliares:** las carpetas enumeradas en «Resultados históricos
y auxiliares», `.venv/`, `.pytest_cache/`, `__pycache__/`, archivos `.pyc` y
cualquier carpeta de salida temporal o intento fallido. No borrar ni mezclar estos
elementos con la entrega vigente.
