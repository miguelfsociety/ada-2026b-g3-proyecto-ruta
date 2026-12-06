# Informe integral de validación — Proyecto ADA G3

## 1. Estado general

- Python: 3.12.10.
- pytest: 9.2.0.
- Matplotlib: 3.11.2.
- Entorno usado: `.venv\Scripts\python.exe`.
- Suite: 294 pruebas aprobadas con `python.exe -B -m pytest -v`.
- Validación funcional: 11 casos compatibles procesados sin errores de ejecución.
- V4 no puede procesarse con el lector actual porque su variante usa dependencias cruzadas y el flujo no es una cadena simple; el JSON no fue modificado.

## 2. Inventario

| Carpeta o conjunto | Cantidad | Clasificación y estado |
|---|---:|---|
| `casos/` | 7 JSON | Casos base propios. Todos procesados. |
| `casos_profesora/` | 1 JSON | Caso del monitor/profesora con 20 etapas. Procesado. |
| `g3/variante_1.json` | 1 JSON | V1 oficial, ponderada por importancia pero con pesos iguales a 1. Procesado. |
| `g3/variante_2.json` | 1 JSON | V2 oficial. Procesado y comparado con fuerza bruta. |
| `g3/variante_3.json` | 1 JSON | V3 oficial como DAG sin cruces. Procesado. |
| `g3/variante_4.json` | 1 JSON | V4 con cruces. No compatible con el lector actual. |
| `tests/` | 294 pruebas | Suite completa aprobada. |
| `resultados/` | 7 JSON, 7 trazas y resumen | Evidencias antiguas de ejecución base. |
| `resultados_revision/` | Casos base y G3 | Evidencias de una revisión previa. |
| `resultados_profesora/` | Caso del monitor | Evidencias previas del caso de la profesora. |
| `resultados_experimentales/` | 125 mediciones, 5 gráficos | Primera ronda ya ejecutada; no contiene V1 ponderada sintética. |
| `resultados_validacion_integral/` | Evidencia nueva | Ejecución integral sin sobrescribir resultados anteriores. |
| `resultados_escalabilidad/` | 325 mediciones, 65 resúmenes, 13 gráficos | Segunda ronda sintética separada por variable. |

## 3. Pruebas automatizadas

Las pruebas relevantes incluyen:

- Mochila contra fuerza bruta: `test_dp_igual_a_fuerza_bruta`.
- Voraz clásico y cota: `test_voraz_cubre_y_respeta_cota`.
- DP exacta por categorías contra fuerza bruta: `test_exacta_por_categorias_igual_a_fuerza_bruta`.
- V1 contra enumeración independiente: `test_v1_optimo_por_cantidad_dp_igual_a_enumeracion_independiente`.
- V2 contra enumeración de 4^n: `test_v2_dp_igual_a_exhaustiva_en_instancias_pequenas`.
- V3 contra referencia independiente: `test_v3_enumeracion_contra_referencia_independiente`.
- Casos oficiales de V1, V2 y V3: pruebas de lectura y resolución correspondientes.

## 4. Ejecución de casos oficiales

| Caso | Parte | Resultado | Restricción / referencia |
|---|---|---|---|
| `caso_01_formalizacion` | Mochila | Reducción 8, costo 6 | Presupuesto respetado |
| `caso_01_formalizacion` | Auditoría | 2 auditorías | Óptimo exacto 2 |
| Casos base 02-07 | Mochila y auditoría | Procesados | Ver resumen y JSON por caso |
| Caso del monitor | Mochila | Reducción 55, costo 72 | Presupuesto 72 respetado |
| Caso del monitor | Auditoría | 4 auditorías | Óptimo exacto 4 |
| V1 | Mochila | Sin aceleraciones | Presupuesto 0 |
| V1 | Auditoría ponderada | 3 interacciones, cobertura completa | Óptimo por número 3; todas las importancias oficiales son iguales a 1 |
| V2 | DP conjunta | Presupuesto 30/30, reducción 31 | Cobertura completa; coincide con fuerza bruta |
| V3 | Enumeración DAG | Duración 69 -> 48, costo 19/20 | 367/1024 combinaciones factibles; ruta crítica final verificada |
| V4 | Lectura | Error esperado de formato | Cruces no compatibles con la cadena simple de V1/V2 y el DAG sin cruces de V3 |

## 5. Optimalidad y restricciones

- La mochila fue comparada por las pruebas contra fuerza bruta.
- La auditoría exacta fue comparada contra fuerza bruta y cubrió todos los casos pequeños de la suite.
- V1 ponderada:
  - El JSON oficial tiene pesos uniformes, por lo que no demuestra diferencias causadas por el ponderado.
  - Se añadió una validación sintética independiente con pesos no uniformes: los controles dieron voraz 4/4/2 frente a óptimos brutos 4/4/2 en casos `(n,r)=(8,5),(10,6),(12,6)`.
- V2 respetó presupuesto y cobertura completa en el caso oficial; la fuerza bruta confirmó reducción máxima 31 con gasto 30.
- V3 respetó dependencias, costo y ruta crítica; el caso oficial tuvo dos rutas críticas finales y una selección óptima verificada por reconstrucción.

## 6. Auditoría de resultados anteriores

`resultados/` contiene las ejecuciones originales de los siete casos base. `resultados_revision/` contiene una revisión posterior de los casos base, el monitor y las tres variantes implementadas. `resultados_experimentales/` contiene la primera ronda y mide correctamente las llamadas base y V2/V3.

La primera ronda no mide V1 ponderada: su serie `auditoria_voraz` llama a `auditoria.voraz`, no a `voraz_ponderada_por_importancia`. Esta limitación queda cubierta por la segunda ronda, que sí llama a la función ponderada con pesos no uniformes.

## 7. Metodología de escalabilidad

- Generación sintética con semillas deterministas.
- Generación fuera del cronómetro.
- Una ejecución de calentamiento por instancia.
- Cinco repeticiones por punto.
- Mediana, mínimo, máximo, Q1 y Q3.
- `time.perf_counter()` para tiempos.
- `tracemalloc` en llamada separada para pico de memoria.
- I/O y impresión excluidos del algoritmo.
- Curvas teóricas normalizadas, no tratadas como tiempos medidos.

## 8. Segunda ronda de escalabilidad

Se generaron 325 mediciones individuales y 65 filas resumidas.

| Familia | Variaciones ejecutadas | Máximo ejecutado | Evidencia |
|---|---|---|---|
| Mochila | `n`: 16-80 con B=80; `B`: 20-320 con n=40 | n=80, B=320 | 13 gráficas relevantes |
| Voraz clásico | `n`: 16-80 con r=8; `r`: 4-12 con n=32 | n=80, r=12 | Cobertura completa |
| Exacta | `n`: 16-80 con r=8; `r`: 4-12 con n=32 | n=80, r=12 | 4096 máscaras a r=12 |
| V1 ponderada | `n`: 16-80 con r=8, pesos no uniformes | n=80 | Implementación real ponderada |
| V2 | `n`: 8-24; `r`: 2-6; `B`: 12-60 | n=24, r=6, B=60 | Estados reales no instrumentados |
| V3 | `n`: 6-14; densidad: 25%-100%; `B`: 10-50 | n=14 | Subconjuntos totales, descartados y evaluados registrados |

La evidencia muestra crecimiento contra `n` o contra la variable secundaria fijando los demás parámetros. No demuestra complejidad asintótica formal ni el crecimiento simultáneo de todas las variables.

## 9. Tamaños máximos y límites prácticos

- Exacta: r=12 con n=32 fue ejecutada y tomó alrededor de 3.154 ms medidos.
- V2: r=6, n=24 y B=60 fueron ejecutados.
- V3: n=14 fue ejecutado con 16.384 subconjuntos; el siguiente tamaño no se ejecutó porque duplicaría el espacio combinatorio.
- No se consideró el caso V4 por incompatibilidad del formato con el lector.

## 10. Gráficas

La carpeta `resultados_escalabilidad/` contiene 13 PNG:

- Mochila: `n` y `B`.
- Voraz clásico: `n` y `r`.
- Exacta: `n` y `r`.
- V1: `n`.
- V2: `n`, `r` y `B`.
- V3: `n`, densidad y `B`.

## 11. Complejidades contrastadas

- Mochila: `O(nB)`.
- Voraz clásico: `O(nr min(n,r))`; para `n≥r` puede simplificarse a `O(nr²)`.
- Exacta: `O(n2^r)`.
- V1: el voraz ponderado mantiene el recorrido por máscaras/interacciones y es compatible con `O(nr min(n,r))`; su cota aproximada es `H(d_w)`.
- V2: `O(n(B+1)2^r)` como cota superior de estados y transiciones; la implementación usa estados dispersos.
- V3: `O(2^n(n+m))`.

## 12. Problemas encontrados

- V4 no está implementado y fue rechazado por el lector al detectar el DAG con cruces como una cadena inválida.
- La primera ronda no incluye V1 ponderada sintética; esta limitación fue corregida por la segunda ronda.
- La medición de memoria con `tracemalloc` es una aproximación a las asignaciones del intérprete, no RSS físico.
- V2 no expone un contador real de estados alcanzados.
- Las tendencias de esta máquina no constituyen prueba asintótica formal.

## 13. Archivos nuevos

### Nueva evidencia

- `ruta/escalabilidad.py`
- `resultados_validacion_integral/`
- `resultados_escalabilidad/`
- Comando reproducible añadido a `README.md`

### Archivos no modificados

- Algoritmos principales.
- Modelos.
- JSON oficiales.
- Pruebas existentes.

## 14. Comandos reproducibles

```powershell
.\.venv\Scripts\python.exe -B -m pytest -v
.\.venv\Scripts\python.exe -B -m ruta.ejecutar casos casos_profesora g3\variante_1.json g3\variante_2.json g3\variante_3.json g3\variante_4.json --salida resultados_validacion_integral --repeticiones 5
.\.venv\Scripts\python.exe -B -m ruta.escalabilidad --salida resultados_escalabilidad --semilla 20261206 --repeticiones 5
git diff --check
```

## 15. Recomendaciones para la sustentación

Presentar separadamente pruebas funcionales, ejecución oficial, referencias exactas y escalabilidad. Declarar que V1 oficial usa pesos iguales y que la evidencia ponderada proviene de instancias sintéticas no oficiales. Declarar que V4 no está implementado. Presentar V2 como DP exacta de estados dispersos y no como recorrido obligado de toda la cota superior. Presentar V3 con el conteo real de subconjuntos factibles y descartados, sin afirmar que una caída empírica invalida o reemplaza la cota exponencial.
