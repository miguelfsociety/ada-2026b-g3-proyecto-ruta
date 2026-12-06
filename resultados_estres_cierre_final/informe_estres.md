# Informe de pruebas de estrés

- Fecha: 2026-12-06T01:56:39-05:00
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
- Mayor tiempo máximo observado: 407.876100 ms.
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
| aceleracion | B | 100 | 1000 | 0 | 100 |  | OK | 3 | 7.909600 | 7.763400 | 7.911200 | 1075344 | 1075360 |
| aceleracion | B | 250 | 1000 | 0 | 250 |  | OK | 3 | 19.321500 | 19.103600 | 19.671600 | 3071936 | 3071952 |
| aceleracion | B | 500 | 1000 | 0 | 500 |  | OK | 3 | 43.177500 | 42.917900 | 43.504600 | 7184716 | 7184732 |
| aceleracion | B | 1000 | 1000 | 0 | 1000 |  | OK | 3 | 92.090400 | 91.830500 | 92.771500 | 17277996 | 17278012 |
| aceleracion | B | 1600 | 1000 | 0 | 1600 |  | OK | 3 | 151.925100 | 149.077200 | 195.804800 | 32597612 | 32597628 |
| aceleracion | n | 250 | 250 | 0 | 800 |  | OK | 3 | 17.764000 | 17.608100 | 23.373600 | 4183568 | 4183584 |
| aceleracion | n | 500 | 500 | 0 | 800 |  | OK | 3 | 35.388300 | 34.814400 | 35.625100 | 7413420 | 7413436 |
| aceleracion | n | 1000 | 1000 | 0 | 800 |  | OK | 3 | 71.480400 | 70.661400 | 73.085600 | 12873516 | 12873532 |
| aceleracion | n | 1500 | 1500 | 0 | 800 |  | OK | 3 | 107.330900 | 107.247200 | 109.161000 | 17679884 | 17679900 |
| aceleracion | n | 2000 | 2000 | 0 | 800 |  | OK | 3 | 151.125100 | 147.760300 | 153.327600 | 22516236 | 22516252 |
| auditoria_exacta | n | 250 | 250 | 8 | 0 |  | OK | 3 | 3.009700 | 2.792900 | 3.761100 | 8440 | 8440 |
| auditoria_exacta | n | 500 | 500 | 8 | 0 |  | OK | 3 | 5.831300 | 5.805600 | 5.941400 | 12588 | 12588 |
| auditoria_exacta | n | 1000 | 1000 | 8 | 0 |  | OK | 3 | 12.650400 | 12.400300 | 12.701300 | 19328 | 19328 |
| auditoria_exacta | n | 2000 | 2000 | 8 | 0 |  | OK | 3 | 26.819300 | 25.418200 | 27.270700 | 27720 | 27720 |
| auditoria_exacta | n | 4000 | 4000 | 8 | 0 |  | OK | 3 | 52.359700 | 51.246400 | 52.804000 | 45480 | 45480 |
| auditoria_exacta | r | 4 | 80 | 4 | 0 |  | OK | 3 | 0.092800 | 0.092500 | 0.095300 | 1272 | 1272 |
| auditoria_exacta | r | 6 | 80 | 6 | 0 |  | OK | 3 | 0.495600 | 0.480400 | 0.550800 | 2456 | 2456 |
| auditoria_exacta | r | 8 | 80 | 8 | 0 |  | OK | 3 | 0.892600 | 0.873300 | 0.910700 | 7032 | 7032 |
| auditoria_exacta | r | 10 | 80 | 10 | 0 |  | OK | 3 | 3.730400 | 3.628000 | 3.783600 | 29368 | 29368 |
| auditoria_exacta | r | 12 | 80 | 12 | 0 |  | OK | 3 | 15.131700 | 15.018800 | 15.380900 | 123444 | 123444 |
| auditoria_exacta | r | 14 | 80 | 14 | 0 |  | OK | 3 | 69.982100 | 69.353700 | 71.692800 | 602060 | 602060 |
| auditoria_voraz | densidad | 0.01 | 5000 | 80 | 0 |  | OK | 3 | 13.121100 | 12.957100 | 13.405700 | 134624 | 134624 |
| auditoria_voraz | densidad | 0.03 | 5000 | 80 | 0 |  | OK | 3 | 10.131700 | 10.130000 | 10.142200 | 206188 | 206188 |
| auditoria_voraz | densidad | 0.08 | 5000 | 80 | 0 |  | OK | 3 | 11.321300 | 11.304900 | 12.318700 | 238100 | 238100 |
| auditoria_voraz | densidad | 0.15 | 5000 | 80 | 0 |  | OK | 3 | 14.983100 | 14.877400 | 15.026400 | 241816 | 241816 |
| auditoria_voraz | densidad | 0.25 | 5000 | 80 | 0 |  | OK | 3 | 20.447600 | 20.391500 | 20.538500 | 242536 | 242536 |
| auditoria_voraz | n | 500 | 500 | 80 | 0 |  | OK | 3 | 1.232300 | 1.225800 | 1.311400 | 24424 | 24424 |
| auditoria_voraz | n | 1000 | 1000 | 80 | 0 |  | OK | 3 | 2.526500 | 2.451800 | 2.591100 | 48812 | 48812 |
| auditoria_voraz | n | 2000 | 2000 | 80 | 0 |  | OK | 3 | 4.649200 | 4.639500 | 4.734400 | 95060 | 95060 |
| auditoria_voraz | n | 5000 | 5000 | 80 | 0 |  | OK | 3 | 12.130400 | 11.541100 | 12.571000 | 238272 | 238272 |
| auditoria_voraz | n | 10000 | 10000 | 80 | 0 |  | OK | 3 | 23.378000 | 23.158200 | 23.881400 | 476872 | 476872 |
| auditoria_voraz | r | 8 | 5000 | 8 | 0 |  | OK | 3 | 3.488800 | 3.412000 | 3.522000 | 42448 | 42448 |
| auditoria_voraz | r | 16 | 5000 | 16 | 0 |  | OK | 3 | 4.724500 | 4.668000 | 4.926300 | 108732 | 108732 |
| auditoria_voraz | r | 32 | 5000 | 32 | 0 |  | OK | 3 | 6.129600 | 6.106300 | 6.224600 | 167932 | 167932 |
| auditoria_voraz | r | 64 | 5000 | 64 | 0 |  | OK | 3 | 9.823800 | 9.820400 | 9.947800 | 224704 | 224704 |
| auditoria_voraz | r | 120 | 5000 | 120 | 0 |  | OK | 3 | 15.279100 | 14.821500 | 15.422000 | 260972 | 260972 |
| variante_1 | n | 500 | 500 | 80 | 0 |  | OK | 3 | 22.938800 | 22.603800 | 22.953800 | 25152 | 25152 |
| variante_1 | n | 1000 | 1000 | 80 | 0 |  | OK | 3 | 46.615800 | 46.330400 | 47.193300 | 49300 | 49300 |
| variante_1 | n | 2000 | 2000 | 80 | 0 |  | OK | 3 | 94.450400 | 93.236200 | 95.893200 | 95868 | 95868 |
| variante_1 | n | 5000 | 5000 | 80 | 0 |  | OK | 3 | 195.371400 | 195.267800 | 221.245900 | 238712 | 238712 |
| variante_1 | n | 10000 | 10000 | 80 | 0 |  | OK | 3 | 402.255700 | 395.277100 | 407.876100 | 477092 | 477092 |
| variante_2 | B | 8 | 8 | 4 | 8 |  | OK | 3 | 0.320000 | 0.318300 | 0.326100 | 18280 | 18304 |
| variante_2 | B | 16 | 8 | 4 | 16 |  | OK | 3 | 0.754800 | 0.740100 | 0.757600 | 61888 | 61912 |
| variante_2 | B | 24 | 8 | 4 | 24 |  | OK | 3 | 1.004700 | 0.995300 | 1.067600 | 67000 | 67024 |
| variante_2 | B | 32 | 8 | 4 | 32 |  | OK | 3 | 0.905200 | 0.893300 | 0.987400 | 93416 | 93440 |
| variante_2 | B | 40 | 8 | 4 | 40 |  | OK | 3 | 1.403300 | 1.389200 | 1.405700 | 108768 | 108768 |
| variante_2 | n | 4 | 4 | 4 | 25 |  | OK | 3 | 0.142300 | 0.133800 | 0.147000 | 17672 | 17696 |
| variante_2 | n | 6 | 6 | 4 | 25 |  | OK | 3 | 0.450100 | 0.436600 | 0.459900 | 45096 | 45120 |
| variante_2 | n | 8 | 8 | 4 | 25 |  | OK | 3 | 0.876600 | 0.874600 | 1.487900 | 54424 | 54448 |
| variante_2 | n | 10 | 10 | 4 | 25 |  | OK | 3 | 1.378900 | 1.365900 | 1.395100 | 105808 | 105832 |
| variante_2 | n | 12 | 12 | 4 | 25 |  | OK | 3 | 2.242400 | 2.194600 | 2.248700 | 185608 | 185608 |
| variante_2 | r | 2 | 8 | 2 | 25 |  | OK | 3 | 0.539100 | 0.520300 | 0.546100 | 33960 | 33984 |
| variante_2 | r | 3 | 8 | 3 | 25 |  | OK | 3 | 0.711600 | 0.700400 | 0.735900 | 37824 | 37848 |
| variante_2 | r | 4 | 8 | 4 | 25 |  | OK | 3 | 0.699800 | 0.680600 | 0.704700 | 35856 | 35880 |
| variante_2 | r | 5 | 8 | 5 | 25 |  | OK | 3 | 0.978400 | 0.973800 | 0.986900 | 63656 | 63680 |
| variante_2 | r | 6 | 8 | 6 | 25 |  | OK | 3 | 1.477300 | 1.468600 | 1.715300 | 140152 | 140176 |
| variante_3 | B | 10 | 12 | 0 | 10 | 26 | OK | 3 | 10.588400 | 10.396400 | 10.753900 | 57897 | 228417 |
| variante_3 | B | 20 | 12 | 0 | 20 | 26 | OK | 3 | 46.680600 | 46.008700 | 46.962000 | 58688 | 229208 |
| variante_3 | B | 30 | 12 | 0 | 30 | 26 | OK | 3 | 193.029200 | 189.928100 | 194.081000 | 58729 | 229041 |
| variante_3 | B | 40 | 12 | 0 | 40 | 26 | OK | 3 | 235.774900 | 231.882700 | 238.106000 | 58520 | 229040 |
| variante_3 | B | 50 | 12 | 0 | 50 | 26 | OK | 3 | 228.219300 | 226.619900 | 231.265000 | 58576 | 229096 |
| variante_3 | densidad | 0.25 | 12 | 0 | 20 | 16 | OK | 3 | 53.364200 | 52.158000 | 54.314200 | 58577 | 229025 |
| variante_3 | densidad | 0.4 | 12 | 0 | 20 | 26 | OK | 3 | 53.259900 | 51.802700 | 55.113700 | 58681 | 229201 |
| variante_3 | densidad | 0.6 | 12 | 0 | 20 | 40 | OK | 3 | 106.961100 | 106.804500 | 107.699800 | 58808 | 229328 |
| variante_3 | densidad | 0.8 | 12 | 0 | 20 | 53 | OK | 3 | 121.373600 | 120.476100 | 123.320100 | 59336 | 229856 |
| variante_3 | densidad | 1.0 | 12 | 0 | 20 | 66 | OK | 3 | 53.426900 | 53.040300 | 53.811000 | 59441 | 229889 |
| variante_3 | n | 6 | 6 | 0 | 20 | 6 | OK | 3 | 1.548700 | 1.547700 | 1.565200 | 10097 | 10417 |
| variante_3 | n | 8 | 8 | 0 | 20 | 11 | OK | 3 | 5.782700 | 5.749200 | 6.143100 | 25841 | 26289 |
| variante_3 | n | 10 | 10 | 0 | 20 | 18 | OK | 3 | 36.082600 | 35.821600 | 36.156900 | 90496 | 91072 |
| variante_3 | n | 12 | 12 | 0 | 20 | 26 | OK | 3 | 48.131000 | 46.479300 | 49.257300 | 58601 | 229121 |
| variante_3 | n | 14 | 14 | 0 | 20 | 36 | OK | 3 | 193.664900 | 193.147100 | 197.184100 | 102041 | 102873 |
| variante_3 | n | 16 | 16 | 0 | 20 | 48 | OK | 3 | 274.773300 | 273.013500 | 274.988500 | 41536 | 158656 |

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
