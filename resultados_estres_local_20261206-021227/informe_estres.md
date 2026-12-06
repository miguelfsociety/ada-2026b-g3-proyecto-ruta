# Informe de pruebas de estrés

- Fecha: 2026-12-06T02:15:31-05:00
- Python: 3.12.10
- Plataforma: Windows-11-10.0.26300-SP0
- Semilla base: 20261206; repeticiones por punto: 3.
- Un calentamiento por punto. Generación previa al cronómetro.
- Tiempo: `time.perf_counter()`; memoria: pico `tracemalloc` en una llamada aparte.
- Timeout duro por punto: 86400 s. Los puntos fuera de los límites preventivos se marcan `SKIPPED_LIMIT`; los que exceden el timeout se terminan y registran.
- Los tiempos no incluyen serialización de resultados ni salida de consola.
- La memoria reportada es memoria Python rastreada, no RSS del proceso.
- Dimensiones: n cuenta etapas en aceleración, V2 y V3, e interacciones candidatas en auditoría clásica, exacta y V1; V2 asocia una interacción por etapa. r cuenta categorías; B es presupuesto; m cuenta dependencias del DAG.
- En auditoría, densidad es la probabilidad p usada al generar coberturas antes de reparar categorías sin cobertura; por eso la densidad final puede diferir ligeramente.

## Resultado de la ejecución

- Puntos resumidos: 72; puntos con mediciones: 72.
- Timeouts: 0; omitidos por límites: 0; errores: 0.
- Mayor tiempo máximo observado: 386.736500 ms.
- Mayor pico de memoria observado: 32597628 bytes.
- Máximo n ejecutado por familia: {"aceleracion": 2000, "auditoria_exacta": 4000, "auditoria_voraz": 10000, "variante_1": 10000, "variante_2": 12, "variante_3": 16}.

## Parámetros y límites preventivos

- Límites aplicados: `{"max_dp_cells": 2000000, "max_exact_ops": 2000000, "max_greedy_ops": 100000000, "max_v2_states_upper_bound": 25000, "max_v3_n": 16, "max_v3_operations_upper_bound": 10000000, "timeout_seconds_per_point": 86400.0}`.
- Mochila: n=250..2000 con B=800; B=100..1600 con n=1000.
- Voraz clásico: n=500..10000 con r=80; r=8..120 con n=5000; densidad p=0.01..0.25 con n=5000,r=80.
- V1: algoritmo de importancia real, n=500..10000, r=80, p=0.08; pesos uniformes aleatorios enteros 1..100, forzando no uniformidad.
- Exacta: n=250..4000 con r=8; r=4..14 con n=80. El límite se basa en n·2ʳ.
- V2: n=4..12, r=2..6 y B=8..40 en barridos separados. La DP es dispersa; el código no expone un contador real de estados. Se registra la cota superior n(B+1)2ʳ, no estados observados.
- V3: n=6..16; densidad 0.25..1.0 y B=10..50 en barridos separados con n=12. Se registran subconjuntos, podas por presupuesto y evaluaciones de ruta crítica.

## Estadísticas por punto

| Familia | Variable | Valor | n | r | B | m | Estado | Reps | Mediana ms | Mín ms | Máx ms | Memoria pico mediana bytes | Memoria pico máx bytes |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| aceleracion | B | 100 | 1000 | 0 | 100 |  | OK | 3 | 7.755600 | 7.515900 | 8.304100 | 1075344 | 1075360 |
| aceleracion | B | 250 | 1000 | 0 | 250 |  | OK | 3 | 18.903500 | 18.877600 | 19.271900 | 3071936 | 3071952 |
| aceleracion | B | 500 | 1000 | 0 | 500 |  | OK | 3 | 43.233900 | 42.916300 | 43.838200 | 7184716 | 7184732 |
| aceleracion | B | 1000 | 1000 | 0 | 1000 |  | OK | 3 | 89.127500 | 88.845500 | 90.666400 | 17277996 | 17278012 |
| aceleracion | B | 1600 | 1000 | 0 | 1600 |  | OK | 3 | 148.486800 | 147.990900 | 149.505400 | 32597612 | 32597628 |
| aceleracion | n | 250 | 250 | 0 | 800 |  | OK | 3 | 18.025600 | 17.115300 | 18.908100 | 4183568 | 4183584 |
| aceleracion | n | 500 | 500 | 0 | 800 |  | OK | 3 | 34.813500 | 34.459100 | 35.244100 | 7413420 | 7413436 |
| aceleracion | n | 1000 | 1000 | 0 | 800 |  | OK | 3 | 71.603800 | 71.049500 | 72.428800 | 12873516 | 12873532 |
| aceleracion | n | 1500 | 1500 | 0 | 800 |  | OK | 3 | 106.633000 | 106.286300 | 110.745300 | 17679884 | 17679900 |
| aceleracion | n | 2000 | 2000 | 0 | 800 |  | OK | 3 | 141.276500 | 141.148000 | 141.770200 | 22516236 | 22516252 |
| auditoria_exacta | n | 250 | 250 | 8 | 0 |  | OK | 3 | 2.620900 | 2.607200 | 2.667000 | 8440 | 8440 |
| auditoria_exacta | n | 500 | 500 | 8 | 0 |  | OK | 3 | 6.106400 | 5.961600 | 6.129300 | 12588 | 12588 |
| auditoria_exacta | n | 1000 | 1000 | 8 | 0 |  | OK | 3 | 12.369000 | 12.238000 | 12.521700 | 19328 | 19328 |
| auditoria_exacta | n | 2000 | 2000 | 8 | 0 |  | OK | 3 | 25.610100 | 25.494700 | 25.881800 | 27720 | 27720 |
| auditoria_exacta | n | 4000 | 4000 | 8 | 0 |  | OK | 3 | 50.790700 | 50.706600 | 53.135200 | 45480 | 45480 |
| auditoria_exacta | r | 4 | 80 | 4 | 0 |  | OK | 3 | 0.093800 | 0.089900 | 0.097600 | 1272 | 1272 |
| auditoria_exacta | r | 6 | 80 | 6 | 0 |  | OK | 3 | 0.258100 | 0.256400 | 0.259900 | 2456 | 2456 |
| auditoria_exacta | r | 8 | 80 | 8 | 0 |  | OK | 3 | 0.897700 | 0.885300 | 0.898500 | 7032 | 7032 |
| auditoria_exacta | r | 10 | 80 | 10 | 0 |  | OK | 3 | 3.610100 | 3.493000 | 3.924900 | 29368 | 29368 |
| auditoria_exacta | r | 12 | 80 | 12 | 0 |  | OK | 3 | 14.464900 | 14.450900 | 14.600500 | 123444 | 123444 |
| auditoria_exacta | r | 14 | 80 | 14 | 0 |  | OK | 3 | 69.245700 | 68.977600 | 69.690800 | 602060 | 602060 |
| auditoria_voraz | densidad | 0.01 | 5000 | 80 | 0 |  | OK | 3 | 12.293000 | 12.278900 | 12.350000 | 134624 | 134624 |
| auditoria_voraz | densidad | 0.03 | 5000 | 80 | 0 |  | OK | 3 | 10.005600 | 9.856400 | 10.072600 | 206188 | 206188 |
| auditoria_voraz | densidad | 0.08 | 5000 | 80 | 0 |  | OK | 3 | 11.376100 | 11.272300 | 13.133800 | 238100 | 238100 |
| auditoria_voraz | densidad | 0.15 | 5000 | 80 | 0 |  | OK | 3 | 14.770500 | 14.596400 | 15.336400 | 241816 | 241816 |
| auditoria_voraz | densidad | 0.25 | 5000 | 80 | 0 |  | OK | 3 | 20.340700 | 19.913900 | 20.460200 | 242536 | 242536 |
| auditoria_voraz | n | 500 | 500 | 80 | 0 |  | OK | 3 | 1.270500 | 1.264300 | 1.831000 | 24424 | 24424 |
| auditoria_voraz | n | 1000 | 1000 | 80 | 0 |  | OK | 3 | 2.394800 | 2.394200 | 2.408000 | 48812 | 48812 |
| auditoria_voraz | n | 2000 | 2000 | 80 | 0 |  | OK | 3 | 4.616600 | 4.600700 | 4.694100 | 95060 | 95060 |
| auditoria_voraz | n | 5000 | 5000 | 80 | 0 |  | OK | 3 | 11.709200 | 11.476700 | 11.802700 | 238272 | 238272 |
| auditoria_voraz | n | 10000 | 10000 | 80 | 0 |  | OK | 3 | 22.641900 | 22.571000 | 25.258100 | 476872 | 476872 |
| auditoria_voraz | r | 8 | 5000 | 8 | 0 |  | OK | 3 | 3.181400 | 3.180200 | 3.238900 | 42448 | 42448 |
| auditoria_voraz | r | 16 | 5000 | 16 | 0 |  | OK | 3 | 4.514700 | 4.455900 | 4.570200 | 108732 | 108732 |
| auditoria_voraz | r | 32 | 5000 | 32 | 0 |  | OK | 3 | 5.820700 | 5.743100 | 5.926600 | 167932 | 167932 |
| auditoria_voraz | r | 64 | 5000 | 64 | 0 |  | OK | 3 | 9.780900 | 9.636100 | 9.863200 | 224704 | 224704 |
| auditoria_voraz | r | 120 | 5000 | 120 | 0 |  | OK | 3 | 14.697100 | 14.688700 | 14.982400 | 260972 | 260972 |
| variante_1 | n | 500 | 500 | 80 | 0 |  | OK | 3 | 22.916800 | 22.801000 | 22.937100 | 25152 | 25152 |
| variante_1 | n | 1000 | 1000 | 80 | 0 |  | OK | 3 | 47.143800 | 46.467300 | 54.910700 | 49300 | 49300 |
| variante_1 | n | 2000 | 2000 | 80 | 0 |  | OK | 3 | 92.370400 | 91.335100 | 93.256200 | 95868 | 95868 |
| variante_1 | n | 5000 | 5000 | 80 | 0 |  | OK | 3 | 189.166100 | 188.404700 | 202.183000 | 238712 | 238712 |
| variante_1 | n | 10000 | 10000 | 80 | 0 |  | OK | 3 | 386.314700 | 385.190400 | 386.736500 | 477092 | 477092 |
| variante_2 | B | 8 | 8 | 4 | 8 |  | OK | 3 | 0.317500 | 0.315600 | 0.337400 | 18280 | 18304 |
| variante_2 | B | 16 | 8 | 4 | 16 |  | OK | 3 | 0.776000 | 0.751500 | 0.949100 | 61888 | 61912 |
| variante_2 | B | 24 | 8 | 4 | 24 |  | OK | 3 | 0.997300 | 0.979700 | 1.001200 | 67000 | 67024 |
| variante_2 | B | 32 | 8 | 4 | 32 |  | OK | 3 | 0.896200 | 0.879800 | 0.915000 | 93416 | 93440 |
| variante_2 | B | 40 | 8 | 4 | 40 |  | OK | 3 | 1.429900 | 1.376400 | 1.434600 | 108768 | 108768 |
| variante_2 | n | 4 | 4 | 4 | 25 |  | OK | 3 | 0.132600 | 0.129100 | 0.143900 | 17672 | 17696 |
| variante_2 | n | 6 | 6 | 4 | 25 |  | OK | 3 | 0.427300 | 0.424100 | 0.442000 | 45096 | 45120 |
| variante_2 | n | 8 | 8 | 4 | 25 |  | OK | 3 | 0.908700 | 0.894600 | 0.921600 | 54424 | 54448 |
| variante_2 | n | 10 | 10 | 4 | 25 |  | OK | 3 | 1.423600 | 1.409700 | 1.426000 | 105808 | 105832 |
| variante_2 | n | 12 | 12 | 4 | 25 |  | OK | 3 | 2.167800 | 2.144400 | 3.356200 | 185608 | 185608 |
| variante_2 | r | 2 | 8 | 2 | 25 |  | OK | 3 | 0.544300 | 0.537600 | 0.552100 | 33960 | 33984 |
| variante_2 | r | 3 | 8 | 3 | 25 |  | OK | 3 | 0.730500 | 0.720600 | 0.738900 | 37824 | 37848 |
| variante_2 | r | 4 | 8 | 4 | 25 |  | OK | 3 | 0.665000 | 0.662200 | 0.677900 | 35856 | 35880 |
| variante_2 | r | 5 | 8 | 5 | 25 |  | OK | 3 | 0.990400 | 0.987700 | 1.000600 | 63656 | 63680 |
| variante_2 | r | 6 | 8 | 6 | 25 |  | OK | 3 | 1.421800 | 1.416000 | 1.431600 | 140152 | 140176 |
| variante_3 | B | 10 | 12 | 0 | 10 | 26 | OK | 3 | 10.436300 | 10.365400 | 10.502200 | 57897 | 228417 |
| variante_3 | B | 20 | 12 | 0 | 20 | 26 | OK | 3 | 44.670800 | 44.311000 | 45.129900 | 58688 | 229208 |
| variante_3 | B | 30 | 12 | 0 | 30 | 26 | OK | 3 | 185.041100 | 184.970100 | 188.160700 | 58729 | 229041 |
| variante_3 | B | 40 | 12 | 0 | 40 | 26 | OK | 3 | 219.284100 | 218.509400 | 219.719100 | 58520 | 229040 |
| variante_3 | B | 50 | 12 | 0 | 50 | 26 | OK | 3 | 229.864400 | 225.572900 | 243.876600 | 58576 | 229096 |
| variante_3 | densidad | 0.25 | 12 | 0 | 20 | 16 | OK | 3 | 52.722300 | 52.061900 | 52.837100 | 58577 | 229025 |
| variante_3 | densidad | 0.4 | 12 | 0 | 20 | 26 | OK | 3 | 52.129500 | 51.586700 | 52.356100 | 58681 | 229201 |
| variante_3 | densidad | 0.6 | 12 | 0 | 20 | 40 | OK | 3 | 105.004900 | 103.945500 | 105.048500 | 58808 | 229328 |
| variante_3 | densidad | 0.8 | 12 | 0 | 20 | 53 | OK | 3 | 121.139200 | 120.760500 | 130.602500 | 59336 | 229856 |
| variante_3 | densidad | 1.0 | 12 | 0 | 20 | 66 | OK | 3 | 55.388200 | 54.508700 | 56.136700 | 59441 | 229889 |
| variante_3 | n | 6 | 6 | 0 | 20 | 6 | OK | 3 | 1.572400 | 1.558800 | 1.628400 | 10097 | 10417 |
| variante_3 | n | 8 | 8 | 0 | 20 | 11 | OK | 3 | 5.594700 | 5.580200 | 5.602400 | 25841 | 26289 |
| variante_3 | n | 10 | 10 | 0 | 20 | 18 | OK | 3 | 35.498100 | 35.334800 | 35.881500 | 90496 | 91072 |
| variante_3 | n | 12 | 12 | 0 | 20 | 26 | OK | 3 | 47.616600 | 47.047300 | 48.254200 | 58601 | 229121 |
| variante_3 | n | 14 | 14 | 0 | 20 | 36 | OK | 3 | 194.515000 | 192.722200 | 197.163800 | 102041 | 102873 |
| variante_3 | n | 16 | 16 | 0 | 20 | 48 | OK | 3 | 271.558500 | 271.540500 | 275.268200 | 41536 | 158656 |

## Gráficas

![aceleracion_B_tiempo](aceleracion_B_tiempo.png)
![aceleracion_B_memoria](aceleracion_B_memoria.png)
![aceleracion_n_tiempo](aceleracion_n_tiempo.png)
![aceleracion_n_memoria](aceleracion_n_memoria.png)
![auditoria_exacta_n_tiempo](auditoria_exacta_n_tiempo.png)
![auditoria_exacta_n_memoria](auditoria_exacta_n_memoria.png)
![auditoria_exacta_r_tiempo](auditoria_exacta_r_tiempo.png)
![auditoria_exacta_r_memoria](auditoria_exacta_r_memoria.png)
![auditoria_voraz_densidad_tiempo](auditoria_voraz_densidad_tiempo.png)
![auditoria_voraz_densidad_memoria](auditoria_voraz_densidad_memoria.png)
![auditoria_voraz_n_tiempo](auditoria_voraz_n_tiempo.png)
![auditoria_voraz_n_memoria](auditoria_voraz_n_memoria.png)
![auditoria_voraz_r_tiempo](auditoria_voraz_r_tiempo.png)
![auditoria_voraz_r_memoria](auditoria_voraz_r_memoria.png)
![variante_1_n_tiempo](variante_1_n_tiempo.png)
![variante_1_n_memoria](variante_1_n_memoria.png)
![variante_2_B_tiempo](variante_2_B_tiempo.png)
![variante_2_B_memoria](variante_2_B_memoria.png)
![variante_2_n_tiempo](variante_2_n_tiempo.png)
![variante_2_n_memoria](variante_2_n_memoria.png)
![variante_2_r_tiempo](variante_2_r_tiempo.png)
![variante_2_r_memoria](variante_2_r_memoria.png)
![variante_3_B_tiempo](variante_3_B_tiempo.png)
![variante_3_B_memoria](variante_3_B_memoria.png)
![variante_3_densidad_tiempo](variante_3_densidad_tiempo.png)
![variante_3_densidad_memoria](variante_3_densidad_memoria.png)
![variante_3_n_tiempo](variante_3_n_tiempo.png)
![variante_3_n_memoria](variante_3_n_memoria.png)

## Complejidades y lectura

- Mochila: Θ(n·B′) para la tabla; barridos separan n y B. La medición no extrapola más allá de los puntos ejecutados.
- Voraz clásico: O(n·r·min(n,r)); las series separan n, r y densidad.
- V1 ponderada: cada ronda evalúa interacciones y suma pesos marginales; se mantiene separada del voraz clásico. Los vectores de importancias medidos quedan en el CSV.
- Exacta por categorías: Θ(n·2ʳ), con límites explícitos para el tamaño exponencial.
- V2: cota superior O(n·(B+1)·2ʳ); el número real de estados no se afirma ni se instrumenta.
- V3: O(2ⁿ·(n+m)) en peor caso; se limita a DAG pequeño/mediano y la poda presupuestaria puede reducir evaluaciones reales.
- Las mediciones no prueban formalmente complejidad asintótica ni describen toda instancia posible.

## Limitaciones observadas

- Puntos con timeout: 0; omitidos preventivamente: 0; fallidos: 0.
- Las variantes exponenciales V2 y V3 no se someten a volúmenes masivos. El tamaño máximo configurado limita el espacio de búsqueda antes de ejecutar.
- Los valores de tracemalloc excluyen memoria nativa de extensiones y no sustituyen RSS físico.

## Reproducción

```powershell
.\.venv\Scripts\python.exe -B -m ruta.pruebas_estres --salida resultados_estres --semilla 20261206 --repeticiones 3 --timeout-seconds 86400
```
