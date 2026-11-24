# Proyecto Ruta — Solución base (ADA 2026-B, Grupo 3)

**Repositorio:** https://github.com/miguelfsociety/ada-2026b-g3-proyecto-ruta

**Integrantes:** Jeison Steven Franco y Miguel Angel Gómez Sánchez.

Solución base del Proyecto Ruta de Análisis y Diseño de Algoritmos:

- **Parte 1. Aceleración de la cadena bajo presupuesto.** Programación dinámica tipo Mochila 0/1, exacta, en Θ(n·B′) tiempo y memoria (B′ = mín(B, Σcᵢ)), con reconstrucción de las etapas aceleradas en Θ(n).
- **Parte 2. Cobertura mínima de auditoría.** Algoritmo voraz de Cobertura de Conjuntos en O(n·r·mín(n, r)), con garantía H(d) ≤ H_r veces el óptimo. Para verificar el voraz se calcula además el óptimo exacto con programación dinámica sobre subconjuntos de categorías (si r ≤ 16) o con fuerza bruta (si r > 16 y n ≤ 20).

Por cada caso se reporta el resultado, el tiempo de ejecución y una traza: estados y decisiones de la programación dinámica, etapas aceleradas, costos y elecciones de la cobertura de auditoría.

**Versión del código: 0.2.0** (también en `ruta/__init__.py` y en cada archivo de resultados). Cambios respecto a la 0.1.0:

- Lectura del formato de los casos de la docente.
- Método exacto de auditoría por subconjuntos de categorías y opción `--max-r-exacta`.
- Identificadores de las etapas (E01, E02, …) en la salida.
- Evidencias del caso de prueba del monitor en `resultados_profesora/`.

## Requisitos

- Python 3.10 o superior. La solución base usa solo la biblioteca estándar.
- `pytest` 8.0 o superior, solo para correr las pruebas (`requirements-dev.txt`).

## Instalación

```bash
git clone https://github.com/miguelfsociety/ada-2026b-g3-proyecto-ruta.git
cd ada-2026b-g3-proyecto-ruta
python -m venv .venv
source .venv/bin/activate             # En Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt   # opcional, solo para las pruebas
```

## Uso rápido

Ejecutar los casos de ejemplo de `casos/` y guardar las evidencias en `resultados/`:

```bash
python -m ruta.ejecutar casos --salida resultados
```

Ejecutar los casos de la docente de `casos_profesora/` (ya incluye el caso de prueba del monitor, `entrada_G3_mochila_20_nodos.json`):

```bash
python -m ruta.ejecutar casos_profesora --salida resultados_profesora
```

Para un caso nuevo de la docente basta con copiar su archivo en `casos_profesora/` y repetir el comando; no hay que modificar el código.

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
| `parametros.presupuesto_aceleracion_B` | Presupuesto B de la Parte 1 |
| `parametros.numero_etapas`, `numero_categorias_riesgo` | Se verifica que coincidan con el número de etapas y de categorías |
| `flujo` | Aristas `origen → destino`. Deben formar una cadena simple que recorra todas las etapas; las etapas se ordenan según esa cadena. Si hay bifurcaciones (etapas en paralelo) o etapas por fuera, el caso se rechaza con un mensaje |
| `etapas[].duracion_normal`, `costo_aceleracion`, `reduccion_tiempo_si_acelera` | tᵢ, cᵢ y dᵢ de cada etapa |
| `categorias_riesgo[].id` | Universo de categorías de la Parte 2 |
| `etapas[].riesgos_cubiertos_auditoria_completa` | Categorías que cubre cada etapa como interacción candidata. Para minimizar el número de auditorías, la auditoría completa domina a la parcial |
| `presupuesto_conjunto_aceleracion_y_auditoria`, `importancia`, `variaciones_auditoria` | Corresponden a las variantes; no se usan en esta versión y la traza los registra en una nota |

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
| `<id>_traza.txt` | La misma información en texto legible: notas de lectura, tabla DP y matriz de decisiones (si la tabla tiene hasta 5000 celdas), reconstrucción paso a paso con el identificador de cada etapa, elecciones del voraz y verificación contra el óptimo, con el método exacto usado |
| `resumen.csv` | Una fila por caso y parte: tamaño, resultado, tiempo y detalle |

Los tiempos se miden con `time.perf_counter`, solo sobre el algoritmo (sin lectura ni escritura de archivos) y sin registrar traza. Dependen de la máquina; en Windows el reloj tiene una resolución de 0,0001 ms.

## Generar casos sintéticos

```bash
python -m ruta.generador --id caso_07 --n 30 --B 100 --interacciones 15 --categorias 25 --semilla 7 --salida casos
```

La misma semilla produce siempre el mismo caso.

## Pruebas

```bash
python -m pytest -q
```

Incluyen:

- la comparación de la programación dinámica contra fuerza bruta en 40 instancias aleatorias;
- la verificación de la cota H(d) del voraz contra el óptimo exacto en otras 40;
- la comparación de los dos métodos exactos de auditoría entre sí en otras 40;
- el caso del monitor (reducción 55, selección del voraz y óptimo de 4 auditorías);
- la lectura del formato de la docente (orden según el flujo y rechazo de flujos inválidos);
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
- Los empates se resuelven de forma fija: menor índice en el voraz y no acelerar en la programación dinámica. Otra regla puede producir una solución distinta con el mismo valor.
- Esta versión no implementa las variantes (cobertura ponderada, presupuesto conjunto, etapas en paralelo). En el formato de la docente, un flujo que no es una cadena se rechaza, y los campos de las variantes se leen pero no se usan.
