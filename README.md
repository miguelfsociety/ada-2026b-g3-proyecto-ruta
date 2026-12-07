# Proyecto Ruta — Solución base y variantes (ADA 2026-B, Grupo 3)

**Repositorio:** https://github.com/miguelfsociety/ada-2026b-g3-proyecto-ruta

**Integrantes:** Jeison Steven Franco y Miguel Angel Gómez Sánchez.

Solución del Proyecto Ruta de Análisis y Diseño de Algoritmos.

Solución base (primera entrega):

- **Parte 1. Aceleración de la cadena bajo presupuesto.** Programación dinámica tipo Mochila 0/1, exacta, en Θ(n·B′) tiempo y memoria (B′ = mín(B, Σcᵢ)), con reconstrucción de las etapas aceleradas en Θ(n).
- **Parte 2. Cobertura mínima de auditoría.** Algoritmo voraz de Cobertura de Conjuntos en O(n·r·mín(n, r)), con garantía H(d) ≤ H_r veces el óptimo. Para verificar el voraz se calcula además el óptimo exacto con programación dinámica sobre subconjuntos de categorías (si r ≤ 16) o con fuerza bruta (si r > 16 y n ≤ 20).

Variantes del punto 4.4 (segunda entrega, todas obligatorias). El detalle de cada una está en la sección [Variantes](#variantes):

- **Variante 1. Cobertura ponderada.** Las interacciones tienen costo y las categorías, importancia. Voraz de Chvátal con la cota adaptada H(d_w) ≤ H_W, y óptimo exacto de costo mínimo.
- **Variante 2. Presupuesto conjunto.** Un solo presupuesto para auditar y acelerar. Primero la cobertura de costo mínimo y luego la mochila con lo que sobra; es una descomposición exacta.
- **Variante 3. Etapas en paralelo.** El flujo es un grafo acíclico dirigido (DAG). Primero se calcula la ruta más larga en Θ(n + m) sobre el orden topológico y después se decide qué acelerar: programación dinámica serie-paralelo (exacta si las ramas no se cruzan), fuerza bruta (DAG general) y una heurística voraz sobre la ruta crítica.

Por cada caso se reporta el resultado, el tiempo de ejecución y una traza: estados y decisiones de la programación dinámica, etapas aceleradas, ruta crítica, costos y elecciones de la cobertura de auditoría. El módulo `ruta.experimentos` mide el tiempo para tamaños crecientes de n y lo compara con la función de eficiencia T(n) de cada algoritmo.

**Versión del código: 0.3.1** (también en `ruta/__init__.py` y en cada archivo de resultados).

Cambios respecto a la 0.3.0, adaptados de la propuesta de Jeison en la rama `feat/variantes`:

- Variante 3: se listan todas las rutas críticas empatadas (antes y después de acelerar), con su número total.
- Variante 2:
  - hipótesis de modelado explícita;
  - tabla de decisiones por etapa (auditar, acelerar, costos, riesgos nuevos);
  - verificación del óptimo por enumeración en instancias pequeñas.
- Experimentos:
  - pico de memoria con `tracemalloc` frente a la memoria teórica M(n);
  - barridos del presupuesto B con n fijo para la mochila y la DP serie-paralelo.
- Pruebas de casos borde:
  - empates con duraciones decimales;
  - reducción 0 y presupuesto 0;
  - costos de auditoría inválidos;
  - una misma etapa auditada y acelerada.
- Instrucciones de instalación para Windows (PowerShell).

Cambios de la 0.3.0 respecto a la 0.2.0:

- Las tres variantes del punto 4.4, con sus pruebas y las evidencias de los casos del monitor en `resultados_variantes/`.
- Lectura de flujos que no son cadena (DAG), de `presupuesto_conjunto_aceleracion_y_auditoria`, `costo_auditoria`, `variaciones_auditoria`, `importancia` y `parametros.variante`. `presupuesto_aceleracion_B` ya no es obligatorio si hay presupuesto conjunto.
- Generador de flujos serie-paralelo y generales, costos e importancias de auditoría y presupuesto conjunto.
- Validación experimental (`python -m ruta.experimentos`) con CSV, resumen y gráficas.
- Opción `--max-n-exacta-dag`.

## Requisitos

- Python 3.10 o superior. Los algoritmos usan solo la biblioteca estándar.
- `pytest` 8.0 o superior para las pruebas y `matplotlib` 3.8 o superior para las gráficas de los experimentos (`requirements-dev.txt`). Sin matplotlib los experimentos escriben solo el CSV.

## Instalación

```bash
git clone https://github.com/miguelfsociety/ada-2026b-g3-proyecto-ruta.git
cd ada-2026b-g3-proyecto-ruta
python -m venv .venv
source .venv/bin/activate             # Linux o macOS
pip install -r requirements-dev.txt   # opcional: pruebas y gráficas
```

En Windows (PowerShell):

```powershell
git clone https://github.com/miguelfsociety/ada-2026b-g3-proyecto-ruta.git
cd ada-2026b-g3-proyecto-ruta
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # si lo bloquea: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -r requirements-dev.txt
```

Sin activar el entorno, también se puede usar su intérprete directamente: `.\.venv\Scripts\python.exe -m ruta.ejecutar ...`.

## Uso rápido

Ejecutar los casos de ejemplo de `casos/` y guardar las evidencias en `resultados/`:

```bash
python -m ruta.ejecutar casos --salida resultados
```

Ejecutar el caso de prueba del monitor de la primera entrega (`casos_profesora/`):

```bash
python -m ruta.ejecutar casos_profesora --salida resultados_profesora
```

Ejecutar los casos de prueba de las variantes (`casos_variantes/`, uno por variante):

```bash
python -m ruta.ejecutar casos_variantes --salida resultados_variantes
```

Los cuatro JSON originales del monitor se pueden ejecutar individualmente en PowerShell. Cada salida queda separada y contiene JSON de resultado, traza legible y resumen CSV:

```powershell
.\.venv\Scripts\python.exe -m ruta.ejecutar g3\variante_1.json --salida resultados_aceptacion_monitor\variante_1 --repeticiones 5
.\.venv\Scripts\python.exe -m ruta.ejecutar g3\variante_2.json --salida resultados_aceptacion_monitor\variante_2 --repeticiones 5
.\.venv\Scripts\python.exe -m ruta.ejecutar g3\variante_3.json --salida resultados_aceptacion_monitor\variante_3 --repeticiones 5
.\.venv\Scripts\python.exe -m ruta.ejecutar g3\variante_4.json --salida resultados_aceptacion_monitor\variante_4 --repeticiones 5
```

La variante 4 es una comprobación adicional para un equipo de dos integrantes, no un requisito obligatorio. El control de paralelo sin cruce con presupuesto B=4 permanece pendiente mientras no esté disponible la instancia original completa.

Para un caso nuevo de la docente basta con copiar su archivo en una de esas carpetas (o pasar la ruta del archivo) y repetir el comando; no hay que modificar el código.

Medir los tiempos contra T(n) y generar las gráficas en `resultados_experimentos/` (tarda menos de un minuto):

```bash
python -m ruta.experimentos --salida resultados_experimentos
```

### Opciones de `ruta.ejecutar`

| Opción | Valor por defecto | Descripción |
|---|---|---|
| `rutas` | `casos` | Archivos `.json` o carpetas con casos |
| `--salida` | `resultados` | Carpeta donde se escriben las evidencias |
| `--repeticiones` | `5` | Repeticiones para medir el tiempo (se reportan la mediana y el mínimo) |
| `--max-r-exacta` | `16` | r máximo para el óptimo exacto de auditoría (normal y ponderada) por programación dinámica sobre categorías; `-1` lo desactiva |
| `--max-n-exacta` | `20` | n máximo para el óptimo exacto de auditoría por fuerza bruta, que se usa si r supera el límite anterior; `-1` lo desactiva |
| `--max-n-exacta-dag` | `18` | n máximo para el óptimo exacto de aceleración por fuerza bruta en un flujo que no es serie-paralelo; `-1` lo desactiva |

### Opciones de `ruta.experimentos`

| Opción | Valor por defecto | Descripción |
|---|---|---|
| `--salida` | `resultados_experimentos` | Carpeta de los resultados |
| `--rapido` | no | Tamaños pequeños, para probar |
| `--semillas` | `3` | Instancias distintas por tamaño (se reporta la mediana) |
| `--repeticiones` | `3` | Repeticiones por instancia (se toma la mediana) |
| `--solo` | todos | Nombres de los experimentos que se corren |

## Variantes

### Partes que se ejecutan

Cada parte de un caso se ejecuta si el caso trae los datos que necesita. Si el archivo declara `parametros.variante`, solo se ejecutan las partes de esa variante:

| `parametros.variante` | Partes |
|---|---|
| `auditoria_ponderada` | `auditoria` (base, número de auditorías) y `auditoria_ponderada` |
| `presupuesto_conjunto` | `presupuesto_conjunto` |
| `paralelo_sin_cruce`, `paralelo_con_cruces` | `aceleracion_dag` |
| sin variante o desconocida | Todas las aplicables: `aceleracion` (cadena) o `aceleracion_dag` (DAG), `auditoria`, `auditoria_ponderada` (si hay costos o importancias) y `presupuesto_conjunto` (si hay presupuesto conjunto) |

El caso del monitor de la primera entrega no declara variante y trae importancias, variaciones de auditoría y presupuesto conjunto, así que corre las cuatro partes de una cadena.

### Variante 1 — Cobertura ponderada (`ruta/auditoria.py`)

Hay dos modelos documentados para no confundir importancia de riesgo con costo de interacción.

**A. Modelo estándar sin importancias.** Los r riesgos son elementos de peso 1 y cada interacción j tiene costo cⱼ ≥ 0. El objetivo es cubrir todos los riesgos minimizando la suma de costos. El voraz elige la menor razón cⱼ / |Sⱼ ∩ U|, donde U son los riesgos todavía descubiertos. Si d = máxⱼ |Sⱼ|, para costos no negativos la garantía es costo(voraz) ≤ H(d) · OPT.

**B. Extensión con importancias.** Cada categoría k tiene importancia entera positiva wₖ ≥ 1 y el criterio pasa a ser cⱼ / w(Sⱼ ∩ U), donde w(X) es la suma de importancias. Se define d_ponderado = máxⱼ w(Sⱼ). Bajo costos no negativos e importancias positivas, la garantía adaptada es costo(voraz) ≤ H(d_ponderado) · OPT. H(d) y H(d_ponderado) no son intercambiables.

El formato propio sin costos ni importancias usa A. El formato docente usa B cuando declara costos o importancias distintas de los valores unitarios; en particular, los campos `costo_auditoria` y `variaciones_auditoria` crean interacciones con costos y `categorias_riesgo[].importancia` crea pesos por riesgo.

- **Candidatas.** En el formato de la docente, cada etapa aporta su auditoría completa, con `costo_auditoria` o con el costo de su variación `completa`. Además, cada variación de `variaciones_auditoria` distinta de la completa es otra candidata, con nombre `E01:parcial`.
- **Voraz** (`voraz_ponderado`):
  - En cada paso elige la candidata con menor cⱼ / w(Sⱼ ∩ U), donde U son las categorías sin cubrir. Las razones se comparan con productos cruzados, sin redondeo.
  - Tiempo: O(n·r·mín(n, r)), igual que el voraz base.
- **Cota adaptada.**
  - Si la categoría k se reemplaza por wₖ copias que siempre se cubren juntas, se obtiene una cobertura ponderada solo por costo, con universo de W = Σwₖ elementos y el mismo óptimo. En esa instancia el voraz de Chvátal hace las mismas elecciones.
  - Por Chvátal (1979): costo(voraz) ≤ H(d_w)·OPT, con d_w = máxⱼ w(Sⱼ) ≤ W, es decir, H_r pasa a ser H_W.
  - Con todas las importancias en 1 queda la cota H(d) ≤ H_r de la solución base.
- **Exactos de costo mínimo:**
  - Programación dinámica sobre subconjuntos de categorías (`exacta_ponderada_por_categorias`): Θ(n·2^r) tiempo y Θ(2^r) memoria.
  - Fuerza bruta (`exacta_ponderada`): Θ(n·2^n).

### Variante 2 — Presupuesto conjunto (`ruta/conjunto.py`)

Con un solo presupuesto B se elige qué auditar (S) y qué acelerar (A), con costo(S) + costo(A) ≤ B. S debe cubrir las r categorías y la duración debe ser mínima.

- **Descomposición exacta.**
  - Sea K(b) la mejor duración que se logra acelerando con presupuesto b. K no empeora al aumentar b.
  - Toda solución factible cumple costo(A) ≤ B − costo(S) ≤ B − C*, donde C* es el costo de la cobertura mínima. Por eso ninguna supera a K(B − C*).
  - La pareja (cobertura mínima, aceleración óptima con B − C*) es factible y alcanza ese valor. Por lo tanto, el óptimo conjunto es cobertura de costo mínimo + aceleración óptima con lo que sobra.
  - Tiempo: Θ(n·2^r + n·B) en una cadena. En un DAG, la aceleración se resuelve como en la variante 3.
- **Hipótesis de modelado.** Auditar y acelerar una misma etapa son acciones independientes. Pueden elegirse ambas, sus costos se suman y ninguna cambia el efecto de la otra. En `variante_2`, E01 y E02 se auditan y se aceleran a la vez.
- **Traza.** Muestra una tabla etapa por etapa: qué se audita, qué se acelera, costos y riesgos nuevos. Una etapa auditada sin riesgos nuevos es una auditoría redundante del voraz.
- **Verificación independiente.** Con hasta 16 etapas y 16 candidatas, `verificar_por_enumeracion` revisa todas las auditorías que cubren y todas las aceleraciones, sin usar la descomposición, y confirma el óptimo.
- **Versión aproximada.** Usa el voraz ponderado de cobertura (C_v ≥ C*) y luego la misma aceleración con B − C_v. La traza muestra cuánto presupuesto pierde la aceleración por usar el voraz. Si ni la cobertura cabe en B, el caso es infactible.
  - La salida separa `C*` y `Cv`, los presupuestos restantes `B* = B-C*` y `Bv=B-Cv`, y conserva la última fila DP de la mochila.
  - En una cadena, la reducción perdida se reporta como `DP[n][B*] - DP[n][Bv]`; la duración extra se calcula como `duración_voraz - duración_exacta`.

### Variante 3 — Etapas en paralelo (`ruta/grafo.py`)

El flujo es un DAG con n etapas y m aristas. La duración ya no es la suma de las etapas, sino la longitud de la ruta crítica (la ruta más larga).

1. **Ruta más larga** (`ruta_mas_larga`).
   - Orden topológico por Kahn, que además detecta ciclos.
   - Programación dinámica: ES[v] = máx(EF[u] : u → v) y EF[v] = ES[v] + t′ᵥ.
   - Pasada de vuelta: LS y holgura. Las etapas con holgura 0 son críticas.
   - Tiempo: Θ(n + m).
   - `rutas_criticas` cuenta todas las rutas críticas empatadas con una DP en Θ(n + m) y lista hasta 20. En `variante_3` muestra que, después de acelerar, quedan dos rutas críticas empatadas; por eso el voraz se detiene.
2. **Qué acelerar.** El problema es NP-difícil (la cadena ya es la Mochila 0/1).
   - **Serie-paralelo** (`exacta_serie_paralelo`), exacta cuando las ramas no se cruzan:
     - Cada etapa se convierte en una arista con f(b) = duración mínima con presupuesto b.
     - La red se reduce por composiciones. En serie: f(b) = mín f₁(b₁) + f₂(b − b₁). En paralelo: f(b) = mín máx(f₁(b₁), f₂(b − b₁)).
     - Tiempo: O((n + m)·B′²), pseudo-polinomial.
     - Al reconstruir se quitan las aceleraciones que no acortan la ruta crítica.
     - Si la red no se reduce a una sola arista (hay cruces), el flujo no es serie-paralelo.
   - **Fuerza bruta** (`exacta_fuerza_bruta`), para cualquier DAG: revisa los subconjuntos que caben en B y calcula la ruta más larga de cada uno. Tiempo: O(2^n·(n + m)), con n ≤ `--max-n-exacta-dag`.
   - **Voraz sobre la ruta crítica** (`voraz_ruta_critica`):
     - Mientras quede presupuesto, acelera la etapa crítica según `d_i/c_i`, con `d_i` igual a `reduccion_tiempo_si_acelera`; empates se resuelven por mayor `d_i` y luego menor índice.
     - `g = duración_antes - duración_después` es una reducción marginal usada para verificar el efecto real y guardar la traza, no reemplaza a `d_i` en el desempate.
     - Tiempo: O(n²·(n + m)).
     - No tiene garantía general. En `variante_3` el nuevo desempate oficial alcanza 48 y coincide con el óptimo.

## Formatos de entrada

El programa detecta automáticamente el formato de cada archivo JSON.

### Formato de la docente

Se reconoce por los campos `parametros` y `etapas`:

| Campo | Uso |
|---|---|
| `parametros.variante` | Opcional. Elige las partes que se ejecutan (ver [Variantes](#variantes)) |
| `parametros.presupuesto_aceleracion_B` | Presupuesto B de la Parte 1. Puede faltar si hay presupuesto conjunto |
| `parametros.presupuesto_conjunto_aceleracion_y_auditoria` | Presupuesto de la variante 2 |
| `parametros.numero_etapas`, `numero_categorias_riesgo` | Se verifica que coincidan con el número de etapas y de categorías |
| `flujo` | Aristas `origen → destino`. Si forman una cadena simple que recorre todas las etapas, se usa la Parte 1 base (mochila). Si no, deben formar un DAG (se rechazan ciclos, bucles y aristas repetidas) y las etapas se ordenan topológicamente (variante 3) |
| `etapas[].duracion_normal`, `costo_aceleracion`, `reduccion_tiempo_si_acelera` | tᵢ, cᵢ y dᵢ de cada etapa |
| `categorias_riesgo[].id`, `importancia` | Universo de categorías de la Parte 2 e importancia wₖ (por defecto 1) |
| `etapas[].riesgos_cubiertos_auditoria_completa` | Categorías que cubre la auditoría completa de cada etapa. En la Parte 2 base (minimizar el número de auditorías) es la única candidata de la etapa, porque domina a las parciales |
| `etapas[].costo_auditoria`, `variaciones_auditoria` | Costos y variaciones de la auditoría (variantes 1 y 2) |

### Formato propio

Cada caso puede traer una o las dos partes:

```json
{
  "id": "caso_01",
  "presupuesto_conjunto": 30,
  "aceleracion": {
    "presupuesto": 6,
    "etapas": [
      {"t": 5, "c": 3, "d": 2},
      [8, 4, 5]
    ],
    "aristas": [[1, 2]]
  },
  "auditoria": {
    "categorias": 5,
    "importancias": [1, 2, 1, 1, 3],
    "interacciones": [[1, 2, 3], {"id": "I2", "cubre": [3, 4], "costo": 2}, [4, 5], [1, 5]]
  }
}
```

- **Etapas:** objeto `{"t", "c", "d"}` (con `"nombre"` opcional) o lista `[t, c, d]`. `t` es la duración normal, `c` el costo de acelerar y `d` la reducción.
- **Aristas** (opcional, variante 3): pares `[origen, destino]` con la posición (desde 1) o el nombre de la etapa. Sin aristas, las etapas forman la cadena 1 → 2 → … → n.
- **Categorías:** un entero r (las categorías son 1..r) o una lista de nombres, por ejemplo `["sesgo", "privacidad"]`. `importancias` es opcional (enteros ≥ 1).
- **Interacciones:** lista de categorías que cubre cada una, o un objeto `{"id": "I1", "cubre": [...], "costo": 2}` (costo opcional, entero ≥ 0, por defecto 1).
- **Presupuesto conjunto** (opcional, variante 2): exige las dos partes; con él, `aceleracion.presupuesto` puede faltar.

En los dos formatos se verifica al leer que `c`, los costos y los presupuestos sean enteros ≥ 0, que 0 ≤ d ≤ t, que las importancias sean enteros ≥ 1 y que el flujo sea acíclico. Antes del voraz se verifica que la unión de todas las interacciones cubra las r categorías. Un caso con errores se informa en pantalla y en `resumen.csv`, la ejecución continúa con los demás y el programa termina con código de salida 2.

## Salida

Por cada caso, en la carpeta de salida:

| Archivo | Contenido |
|---|---|
| `<id>.json` | Partes ejecutadas, resultado, tiempos (todas las mediciones, mediana y mínimo), traza completa y metadatos: versión del código, formato de entrada, variante, notas de lectura, fecha, versión de Python y plataforma |
| `<id>_traza.txt` | La misma información en texto legible, por partes. Incluye: tabla DP y reconstrucción de la mochila; tabla ES/EF/LS/holgura y todas las rutas críticas del DAG; función f(b) del flujo serie-paralelo; pasos del voraz sobre la ruta crítica; elecciones de los voraces de cobertura con su costo por importancia; verificación contra el óptimo; plan exacto y aproximado del presupuesto conjunto, con su tabla por etapa y la verificación por enumeración |
| `resumen.csv` | Una fila por caso y parte: tamaño, resultado, tiempo y detalle |

Los tiempos se miden con `time.perf_counter`, solo sobre el algoritmo (sin lectura ni escritura de archivos) y sin registrar traza. Dependen de la máquina; en Windows el reloj tiene una resolución de 0,0001 ms.

## Generar casos sintéticos

```bash
python -m ruta.generador --id caso_07 --n 30 --B 100 --interacciones 15 --categorias 25 --semilla 7 --salida casos
python -m ruta.generador --id dag_01 --n 12 --B 40 --interacciones 10 --categorias 8 --semilla 3 \
    --flujo serie_paralelo --costos-auditoria --importancias --presupuesto-conjunto 60 --salida casos
```

La misma semilla produce siempre el mismo caso. Las opciones de las variantes son:

- `--flujo cadena|serie_paralelo|general` y `--grado`;
- `--costos-auditoria` e `--importancias`;
- `--presupuesto-conjunto`.

Sin ellas, el caso es idéntico al de la versión 0.2.0.

## Validación experimental

`python -m ruta.experimentos` corre 10 experimentos, con 5 tamaños crecientes y 3 semillas por tamaño. En cada uno mide el tiempo y el pico de memoria; la memoria se mide con `tracemalloc` en una llamada aparte, para no afectar el tiempo.

| Experimento | Algoritmo | T(n) | M(n) |
|---|---|---|---|
| `mochila_cadena` | Parte 1, mochila (B = 400) | n·(B′+1) | (n+1)·(B′+1) |
| `mochila_B` | Parte 1, mochila (n = 400, B creciente) | n·(B′+1) | (n+1)·(B′+1) |
| `ruta_mas_larga_dag` | Variante 3, ruta más larga | n + m | n + m |
| `serie_paralelo_dag` | Variante 3, exacto serie-paralelo (B = 40) | (n+m)·(B′+1)² | (n+m)·(B′+1) |
| `serie_paralelo_B` | Variante 3, serie-paralelo (n = 40, B creciente) | (n+m)·(B′+1)² | (n+m)·(B′+1) |
| `fuerza_bruta_dag` | Variante 3, exacto con cruces | 2^n·(n+m) | n + m |
| `voraz_dag` | Variante 3, voraz | n²·(n+m) (cota superior) | n + m |
| `voraz_ponderado` | Variante 1, voraz | n·r·mín(n, r) (cota superior) | n·r |
| `exacta_ponderada_categorias` | Variante 1, exacto | n·2^r | 2^r |
| `presupuesto_conjunto` | Variante 2, exacto | n·2^r + n·B | 2^r + n·B |

Los barridos en B muestran que la mochila crece linealmente con el presupuesto y la DP serie-paralelo, cuadráticamente. Ese es el carácter pseudo-polinomial que pide el enunciado.

En `resultados_experimentos/` quedan tres tipos de archivo:

- `tiempos.csv`: tamaño, T teórica, tiempo, tiempo/T, constante ajustada, pendientes log-log, memoria pico y M teórica.
- `resumen.txt`.
- Dos gráficas por experimento: `<nombre>.png`, con el tiempo medido y c·T(n), y `<nombre>_memoria.png`, con la memoria medida y c·M(n). Las constantes se ajustan por mínimos cuadrados.

La memoria de `tracemalloc` es la de los objetos Python, no la del proceso completo.

Si tiempo/T se mantiene casi constante y la pendiente log-log medida se parece a la teórica, el crecimiento observado coincide con T(n). Para los exactos se usan instancias de peor caso, sin poda. En los voraces la pendiente medida queda por debajo, porque T(n) es una cota de peor caso.

## Pruebas

```bash
python -m pytest -q
```

Incluyen:

- **Solución base:**
  - la programación dinámica contra fuerza bruta en 40 instancias aleatorias;
  - la cota H(d) del voraz contra el óptimo exacto en otras 40;
  - los dos métodos exactos de auditoría entre sí en otras 40;
  - el caso del monitor (reducción 55, selección del voraz y óptimo de 4 auditorías);
  - el formato de la docente (orden según el flujo, flujos no cadena como DAG, rechazo de ciclos);
  - los errores de formato.
- **Variantes:**
  - los cuatro casos de `casos_variantes/` con sus resultados esperados;
  - la ruta más larga contra una recursión independiente;
  - la programación dinámica serie-paralelo y la fuerza bruta contra la enumeración de todos los subconjuntos;
  - el DAG con forma de cadena contra la mochila;
  - los exactos ponderados contra la enumeración y la cota H(d_w) del voraz ponderado;
  - el presupuesto conjunto contra la enumeración de todas las parejas (auditoría, aceleración), y la verificación integrada contra el exacto;
  - todas las rutas críticas (empates, conteo sin listar todas, duraciones decimales);
  - reducción 0, presupuesto 0, costos de auditoría inválidos y una etapa auditada y acelerada a la vez;
  - los nuevos errores de formato;
  - una corrida rápida de los experimentos.

## Estructura del repositorio

```text
ada-2026b-g3-proyecto-ruta/
├── ruta/
│   ├── __init__.py          versión del código
│   ├── modelos.py           estructuras de datos de las instancias y variantes
│   ├── io_casos.py          lectura y validación de los dos formatos JSON (único módulo que conoce los formatos)
│   ├── aceleracion.py       Parte 1: programación dinámica y reconstrucción
│   ├── auditoria.py         Parte 2 y variante 1: factibilidad, voraces y métodos exactos
│   ├── conjunto.py          Variante 2: presupuesto conjunto
│   ├── grafo.py             Variante 3: ruta más larga, serie-paralelo, fuerza bruta y voraz en el DAG
│   ├── ejecutar.py          ejecución por línea de comandos, tiempos y trazas
│   ├── generador.py         generador de casos sintéticos con semilla
│   └── experimentos.py      validación experimental: tiempo y memoria contra T(n) y M(n), CSV y gráficas
├── casos/                   casos de ejemplo (formato propio)
├── resultados/              evidencias de los casos de ejemplo
├── casos_profesora/         caso del monitor de la primera entrega (formato de la docente)
├── resultados_profesora/    evidencias del caso del monitor
├── casos_variantes/         casos de prueba de las variantes (formato de la docente)
├── resultados_variantes/    evidencias de las variantes
├── resultados_experimentos/ tiempos, resumen y gráficas de la validación experimental
├── tests/                   pruebas automáticas
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

## Control B=4 pendiente

El control obligatorio A→B, A→C, B→C, C→D con B=4 no está aprobado porque no se localizaron los datos completos originales. Faltan al menos las duraciones normales `t_i`, los costos de aceleración `c_i` y las reducciones intrínsecas `d_i` de las cuatro etapas. Tampoco se encontró una entrada o prueba que produzca simultáneamente `{B}`/duración 35 y `{C}`/duración 28. No se presenta ninguna instancia artificial como si fuera el control oficial.

## Casos incluidos

| Caso | Propósito |
|---|---|
| `caso_01_formalizacion` | Ejemplos del informe; óptimos conocidos (D* = 15, auditoría mínima 2) |
| `caso_02_reducciones` | Instancias que producen las reducciones de NP-dureza del informe |
| `caso_03_voraz_no_optimo` | El voraz usa 3 auditorías y el óptimo 2; presupuesto que alcanza para todo |
| `caso_04` a `caso_06` | Sintéticos de tamaño creciente (semillas 1, 2 y 3) |
| `caso_07` | Sintético generado con el comando de ejemplo (n = 30, B = 100, r = 25, semilla 7) |
| `casos_profesora/entrada_G3_mochila_20_nodos` | Caso de prueba del monitor: 20 etapas, B = 72, 12 categorías de riesgo; también presupuesto conjunto 100, importancias y auditorías parciales |
| `casos_variantes/variante_1` | Auditoría ponderada por costo: el voraz cuesta 14 (E03, E01, E05, E09) y el óptimo 13 (E01, E05, E06) |
| `casos_variantes/variante_2` | Presupuesto conjunto 30 en una cadena. Exacto: auditar E01 y E02 (7), quedan 23 para acelerar y la duración baja de 120 a 89. Voraz: la auditoría cuesta 10, quedan 20 y la duración queda en 93 |
| `casos_variantes/variante_3` | Paralelo sin cruce (tres ramas entre E01 y E10), B = 20. Ruta crítica 69; óptimo serie-paralelo 48 acelerando E01, E02, E07 y E10; el voraz llega a 48 con el desempate oficial |
| `casos_variantes/variante_4` | Paralelo con cruces (no es serie-paralelo), B = 24. Ruta crítica 75; óptimo por fuerza bruta 49. Esta variante es solo para equipos de tres; se incluye porque el mismo código la resuelve |

## Limitaciones

- La programación dinámica de la mochila es pseudo-polinomial: su tabla tiene (n + 1)(B′ + 1) celdas. Por encima de 50 millones de celdas el programa se detiene con un mensaje en lugar de agotar la memoria. La de serie-paralelo es O((n + m)·B′²) y se detiene por encima de 50 millones de operaciones.
- Los voraces de auditoría no garantizan el óptimo, solo un factor H(d) (o H(d_w) en la ponderada). El óptimo exacto solo se calcula si r ≤ 16 (costo 2^r) o n ≤ 20 (costo 2^n). El presupuesto conjunto exacto necesita ese óptimo; si no es viable, solo se reporta la versión aproximada.
- En un DAG con cruces el exacto es la fuerza bruta (n ≤ 18 por defecto). La reducción serie-paralelo reconoce las composiciones en serie a través de una sola etapa: dos bloques paralelos seguidos con todas las aristas entre ellos (como en `variante_4`) se tratan como cruces. El voraz sobre la ruta crítica no tiene garantía de aproximación.
- Los empates se resuelven de forma fija: menor índice en los voraces, no acelerar en la programación dinámica y menor costo entre los óptimos de la fuerza bruta. Otra regla puede producir una solución distinta con el mismo valor.
