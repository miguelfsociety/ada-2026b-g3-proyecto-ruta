# Informe de pruebas de estrés

- Fecha: 2026-12-06T01:37:09-05:00
- Python: 3.12.10
- Plataforma: Windows-11-10.0.26300-SP0
- Semilla base: 20261206; repeticiones por punto: 3.
- Un calentamiento por punto. Generación previa al cronómetro.
- Tiempo: `time.perf_counter()`; memoria: pico `tracemalloc` en una llamada aparte.
- Timeout duro por punto: 10 s. Los puntos fuera de los límites preventivos se marcan `SKIPPED_LIMIT`; los que exceden el timeout se terminan y registran.
- Los tiempos no incluyen serialización de resultados ni salida de consola.
- La memoria reportada es memoria Python rastreada, no RSS del proceso.
- Dimensiones: n cuenta etapas en aceleración, V2 y V3, e interacciones candidatas en auditoría clásica, exacta y V1; V2 asocia una interacción por etapa. r cuenta categorías; B es presupuesto; m cuenta dependencias del DAG.
- En auditoría, densidad es la probabilidad p usada al generar coberturas antes de reparar categorías sin cobertura; por eso la densidad final puede diferir ligeramente.

## Resultado de la ejecución

- Puntos resumidos: 72; puntos con mediciones: 72.
- Timeouts: 5; omitidos por límites: 0; errores: 0.
- Mayor tiempo máximo observado: 416.700600 ms.
- Mayor pico de memoria observado: 32597628 bytes.
- Máximo n ejecutado por familia: {"aceleracion": 2000, "auditoria_exacta": 4000, "auditoria_voraz": 10000, "variante_1": 10000, "variante_2": 12, "variante_3": 16}.

## Parámetros y límites preventivos

- Límites aplicados: `{"max_dp_cells": 2000000, "max_exact_ops": 2000000, "max_greedy_ops": 100000000, "max_v2_states_upper_bound": 25000, "max_v3_n": 16, "max_v3_operations_upper_bound": 10000000, "timeout_seconds_per_point": 10.0}`.
- Mochila: n=250..2000 con B=800; B=100..1600 con n=1000.
- Voraz clásico: n=500..10000 con r=80; r=8..120 con n=5000; densidad p=0.01..0.25 con n=5000,r=80.
- V1: algoritmo de importancia real, n=500..10000, r=80, p=0.08; pesos uniformes aleatorios enteros 1..100, forzando no uniformidad.
- Exacta: n=250..4000 con r=8; r=4..14 con n=80. El límite se basa en n·2ʳ.
- V2: n=4..12, r=2..6 y B=8..40 en barridos separados. La DP es dispersa; el código no expone un contador real de estados. Se registra la cota superior n(B+1)2ʳ, no estados observados.
- V3: n=6..16; densidad 0.25..1.0 y B=10..50 en barridos separados con n=12. Se registran subconjuntos, podas por presupuesto y evaluaciones de ruta crítica.

## Estadísticas por punto

| Familia | Variable | Valor | n | r | B | m | Estado | Reps | Mediana ms | Mín ms | Máx ms | Memoria pico mediana bytes | Memoria pico máx bytes |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| aceleracion | B | 100 | 1000 | 0 | 100 |  | OK | 3 | 8.014400 | 7.592800 | 8.121000 | 1075344 | 1075360 |
| aceleracion | B | 250 | 1000 | 0 | 250 |  | OK | 3 | 19.826100 | 19.173900 | 20.172000 | 3071936 | 3071952 |
| aceleracion | B | 500 | 1000 | 0 | 500 |  | OK | 3 | 43.792100 | 43.346700 | 44.569000 | 7184716 | 7184732 |
| aceleracion | B | 1000 | 1000 | 0 | 1000 |  | PARCIAL | 2 | 103.657600 | 95.462600 | 111.852600 | 17278004 | 17278012 |
| aceleracion | B | 1600 | 1000 | 0 | 1600 |  | PARCIAL | 1 | 153.246700 | 153.246700 | 153.246700 | 32597628 | 32597628 |
| aceleracion | n | 250 | 250 | 0 | 800 |  | OK | 3 | 17.808000 | 17.496000 | 18.288400 | 4183568 | 4183584 |
| aceleracion | n | 500 | 500 | 0 | 800 |  | OK | 3 | 36.413700 | 36.157700 | 36.685900 | 7413420 | 7413436 |
| aceleracion | n | 1000 | 1000 | 0 | 800 |  | OK | 3 | 73.261000 | 71.706200 | 73.609000 | 12873516 | 12873532 |
| aceleracion | n | 1500 | 1500 | 0 | 800 |  | PARCIAL | 2 | 112.448750 | 109.604800 | 115.292700 | 17679892 | 17679900 |
| aceleracion | n | 2000 | 2000 | 0 | 800 |  | PARCIAL | 1 | 148.232500 | 148.232500 | 148.232500 | 22516252 | 22516252 |
| auditoria_exacta | n | 250 | 250 | 8 | 0 |  | OK | 3 | 2.626800 | 2.622600 | 2.751200 | 8440 | 8440 |
| auditoria_exacta | n | 500 | 500 | 8 | 0 |  | OK | 3 | 6.106300 | 5.897500 | 6.142300 | 12588 | 12588 |
| auditoria_exacta | n | 1000 | 1000 | 8 | 0 |  | OK | 3 | 12.302100 | 12.287200 | 12.343100 | 19328 | 19328 |
| auditoria_exacta | n | 2000 | 2000 | 8 | 0 |  | OK | 3 | 25.779200 | 25.369700 | 27.063600 | 27720 | 27720 |
| auditoria_exacta | n | 4000 | 4000 | 8 | 0 |  | OK | 3 | 51.380000 | 51.080000 | 51.966300 | 45480 | 45480 |
| auditoria_exacta | r | 4 | 80 | 4 | 0 |  | OK | 3 | 0.095800 | 0.093500 | 0.097900 | 1272 | 1272 |
| auditoria_exacta | r | 6 | 80 | 6 | 0 |  | OK | 3 | 0.259800 | 0.256300 | 0.284500 | 2456 | 2456 |
| auditoria_exacta | r | 8 | 80 | 8 | 0 |  | OK | 3 | 0.901500 | 0.896600 | 0.902600 | 7032 | 7032 |
| auditoria_exacta | r | 10 | 80 | 10 | 0 |  | OK | 3 | 3.689500 | 3.609100 | 3.750300 | 29368 | 29368 |
| auditoria_exacta | r | 12 | 80 | 12 | 0 |  | OK | 3 | 15.294100 | 15.054800 | 30.562400 | 123444 | 123444 |
| auditoria_exacta | r | 14 | 80 | 14 | 0 |  | OK | 3 | 73.679900 | 72.902900 | 74.727200 | 602060 | 602060 |
| auditoria_voraz | densidad | 0.01 | 5000 | 80 | 0 |  | OK | 3 | 12.793400 | 12.498400 | 13.361000 | 134624 | 134624 |
| auditoria_voraz | densidad | 0.03 | 5000 | 80 | 0 |  | OK | 3 | 10.281300 | 9.900800 | 10.583000 | 206188 | 206188 |
| auditoria_voraz | densidad | 0.08 | 5000 | 80 | 0 |  | OK | 3 | 11.643600 | 11.340800 | 12.158000 | 238100 | 238100 |
| auditoria_voraz | densidad | 0.15 | 5000 | 80 | 0 |  | OK | 3 | 15.461100 | 15.072200 | 15.525500 | 241816 | 241816 |
| auditoria_voraz | densidad | 0.25 | 5000 | 80 | 0 |  | OK | 3 | 21.483100 | 20.877100 | 22.394300 | 242536 | 242536 |
| auditoria_voraz | n | 500 | 500 | 80 | 0 |  | OK | 3 | 1.255000 | 1.251500 | 1.270500 | 24424 | 24424 |
| auditoria_voraz | n | 1000 | 1000 | 80 | 0 |  | OK | 3 | 2.449700 | 2.425700 | 2.521700 | 48812 | 48812 |
| auditoria_voraz | n | 2000 | 2000 | 80 | 0 |  | OK | 3 | 4.592900 | 4.586300 | 4.665600 | 95060 | 95060 |
| auditoria_voraz | n | 5000 | 5000 | 80 | 0 |  | OK | 3 | 11.959100 | 11.953900 | 11.965300 | 238272 | 238272 |
| auditoria_voraz | n | 10000 | 10000 | 80 | 0 |  | OK | 3 | 23.474100 | 22.755300 | 23.757400 | 476872 | 476872 |
| auditoria_voraz | r | 8 | 5000 | 8 | 0 |  | OK | 3 | 3.305400 | 3.296100 | 3.319600 | 42448 | 42448 |
| auditoria_voraz | r | 16 | 5000 | 16 | 0 |  | OK | 3 | 4.407100 | 4.396400 | 4.483600 | 108732 | 108732 |
| auditoria_voraz | r | 32 | 5000 | 32 | 0 |  | OK | 3 | 6.162100 | 6.064000 | 6.346500 | 167932 | 167932 |
| auditoria_voraz | r | 64 | 5000 | 64 | 0 |  | OK | 3 | 9.805000 | 9.489100 | 10.492700 | 224704 | 224704 |
| auditoria_voraz | r | 120 | 5000 | 120 | 0 |  | OK | 3 | 15.491600 | 15.385900 | 15.543700 | 260972 | 260972 |
| variante_1 | n | 500 | 500 | 80 | 0 |  | OK | 3 | 22.616100 | 22.521000 | 22.681000 | 25152 | 25152 |
| variante_1 | n | 1000 | 1000 | 80 | 0 |  | OK | 3 | 45.707700 | 45.411500 | 47.263800 | 49300 | 49300 |
| variante_1 | n | 2000 | 2000 | 80 | 0 |  | OK | 3 | 92.717700 | 91.908800 | 94.119700 | 95868 | 95868 |
| variante_1 | n | 5000 | 5000 | 80 | 0 |  | OK | 3 | 198.112700 | 190.948800 | 199.365300 | 238712 | 238712 |
| variante_1 | n | 10000 | 10000 | 80 | 0 |  | PARCIAL | 2 | 401.536550 | 386.372500 | 416.700600 | 477092 | 477092 |
| variante_2 | B | 8 | 8 | 4 | 8 |  | OK | 3 | 0.322900 | 0.313700 | 0.327700 | 18280 | 18304 |
| variante_2 | B | 16 | 8 | 4 | 16 |  | OK | 3 | 0.740700 | 0.738600 | 1.823600 | 61888 | 61912 |
| variante_2 | B | 24 | 8 | 4 | 24 |  | OK | 3 | 1.042900 | 1.005000 | 1.142200 | 67000 | 67024 |
| variante_2 | B | 32 | 8 | 4 | 32 |  | OK | 3 | 0.902200 | 0.879300 | 0.950900 | 93416 | 93440 |
| variante_2 | B | 40 | 8 | 4 | 40 |  | OK | 3 | 1.408100 | 1.399200 | 1.414700 | 108768 | 108768 |
| variante_2 | n | 4 | 4 | 4 | 25 |  | OK | 3 | 0.141400 | 0.135700 | 0.150100 | 17672 | 17696 |
| variante_2 | n | 6 | 6 | 4 | 25 |  | OK | 3 | 0.433400 | 0.430000 | 0.509100 | 45096 | 45120 |
| variante_2 | n | 8 | 8 | 4 | 25 |  | OK | 3 | 0.893600 | 0.880200 | 1.067400 | 54424 | 54448 |
| variante_2 | n | 10 | 10 | 4 | 25 |  | OK | 3 | 1.391200 | 1.388200 | 2.342900 | 105808 | 105832 |
| variante_2 | n | 12 | 12 | 4 | 25 |  | OK | 3 | 2.134600 | 2.121800 | 2.141300 | 185608 | 185608 |
| variante_2 | r | 2 | 8 | 2 | 25 |  | OK | 3 | 0.546200 | 0.543200 | 0.552000 | 33960 | 33984 |
| variante_2 | r | 3 | 8 | 3 | 25 |  | OK | 3 | 0.724200 | 0.707100 | 0.754400 | 37824 | 37848 |
| variante_2 | r | 4 | 8 | 4 | 25 |  | OK | 3 | 0.697800 | 0.686300 | 0.732000 | 35856 | 35880 |
| variante_2 | r | 5 | 8 | 5 | 25 |  | OK | 3 | 0.983100 | 0.963500 | 0.983900 | 63656 | 63680 |
| variante_2 | r | 6 | 8 | 6 | 25 |  | OK | 3 | 1.438200 | 1.427100 | 1.551500 | 140152 | 140176 |
| variante_3 | B | 10 | 12 | 0 | 10 | 26 | OK | 3 | 10.728300 | 10.572700 | 10.937600 | 57897 | 228417 |
| variante_3 | B | 20 | 12 | 0 | 20 | 26 | OK | 3 | 45.810200 | 45.097000 | 45.876900 | 58688 | 229208 |
| variante_3 | B | 30 | 12 | 0 | 30 | 26 | OK | 3 | 191.263600 | 185.439500 | 193.691000 | 58729 | 229041 |
| variante_3 | B | 40 | 12 | 0 | 40 | 26 | OK | 3 | 225.432200 | 224.507500 | 232.889200 | 58520 | 229040 |
| variante_3 | B | 50 | 12 | 0 | 50 | 26 | OK | 3 | 228.006200 | 226.889500 | 240.163800 | 58576 | 229096 |
| variante_3 | densidad | 0.25 | 12 | 0 | 20 | 16 | OK | 3 | 53.385400 | 52.789100 | 55.135500 | 58577 | 229025 |
| variante_3 | densidad | 0.4 | 12 | 0 | 20 | 26 | OK | 3 | 52.777800 | 51.652800 | 53.103300 | 58681 | 229201 |
| variante_3 | densidad | 0.6 | 12 | 0 | 20 | 40 | OK | 3 | 107.486100 | 105.427200 | 109.948300 | 58808 | 229328 |
| variante_3 | densidad | 0.8 | 12 | 0 | 20 | 53 | OK | 3 | 126.648600 | 120.057800 | 128.350900 | 59336 | 229856 |
| variante_3 | densidad | 1.0 | 12 | 0 | 20 | 66 | OK | 3 | 53.663500 | 52.454600 | 55.780500 | 59441 | 229889 |
| variante_3 | n | 6 | 6 | 0 | 20 | 6 | OK | 3 | 1.567900 | 1.543200 | 1.590600 | 10097 | 10417 |
| variante_3 | n | 8 | 8 | 0 | 20 | 11 | OK | 3 | 5.499800 | 5.479200 | 5.678400 | 25841 | 26289 |
| variante_3 | n | 10 | 10 | 0 | 20 | 18 | OK | 3 | 35.292500 | 35.162200 | 37.938700 | 90496 | 91072 |
| variante_3 | n | 12 | 12 | 0 | 20 | 26 | OK | 3 | 48.512500 | 46.780900 | 48.994700 | 58601 | 229121 |
| variante_3 | n | 14 | 14 | 0 | 20 | 36 | OK | 3 | 195.037600 | 193.522500 | 199.298100 | 102041 | 102873 |
| variante_3 | n | 16 | 16 | 0 | 20 | 48 | OK | 3 | 282.869200 | 270.143700 | 301.608000 | 41536 | 158656 |

## Gráficas

![aceleracion_B_memoria](aceleracion_B_memoria.png)
![aceleracion_B_tiempo](aceleracion_B_tiempo.png)
![aceleracion_n_memoria](aceleracion_n_memoria.png)
![aceleracion_n_tiempo](aceleracion_n_tiempo.png)
![auditoria_exacta_n_memoria](auditoria_exacta_n_memoria.png)
![auditoria_exacta_n_tiempo](auditoria_exacta_n_tiempo.png)
![auditoria_exacta_r_memoria](auditoria_exacta_r_memoria.png)
![auditoria_exacta_r_tiempo](auditoria_exacta_r_tiempo.png)
![auditoria_voraz_densidad_memoria](auditoria_voraz_densidad_memoria.png)
![auditoria_voraz_densidad_tiempo](auditoria_voraz_densidad_tiempo.png)
![auditoria_voraz_n_memoria](auditoria_voraz_n_memoria.png)
![auditoria_voraz_n_tiempo](auditoria_voraz_n_tiempo.png)
![auditoria_voraz_r_memoria](auditoria_voraz_r_memoria.png)
![auditoria_voraz_r_tiempo](auditoria_voraz_r_tiempo.png)
![variante_1_n_memoria](variante_1_n_memoria.png)
![variante_1_n_tiempo](variante_1_n_tiempo.png)
![variante_2_B_memoria](variante_2_B_memoria.png)
![variante_2_B_tiempo](variante_2_B_tiempo.png)
![variante_2_n_memoria](variante_2_n_memoria.png)
![variante_2_n_tiempo](variante_2_n_tiempo.png)
![variante_2_r_memoria](variante_2_r_memoria.png)
![variante_2_r_tiempo](variante_2_r_tiempo.png)
![variante_3_B_memoria](variante_3_B_memoria.png)
![variante_3_B_tiempo](variante_3_B_tiempo.png)
![variante_3_densidad_memoria](variante_3_densidad_memoria.png)
![variante_3_densidad_tiempo](variante_3_densidad_tiempo.png)
![variante_3_n_memoria](variante_3_n_memoria.png)
![variante_3_n_tiempo](variante_3_n_tiempo.png)

## Complejidades y lectura

- Mochila: Θ(n·B′) para la tabla; barridos separan n y B. La medición no extrapola más allá de los puntos ejecutados.
- Voraz clásico: O(n·r·min(n,r)); las series separan n, r y densidad.
- V1 ponderada: cada ronda evalúa interacciones y suma pesos marginales; se mantiene separada del voraz clásico. Los vectores de importancias medidos quedan en el CSV.
- Exacta por categorías: Θ(n·2ʳ), con límites explícitos para el tamaño exponencial.
- V2: cota superior O(n·(B+1)·2ʳ); el número real de estados no se afirma ni se instrumenta.
- V3: O(2ⁿ·(n+m)) en peor caso; se limita a DAG pequeño/mediano y la poda presupuestaria puede reducir evaluaciones reales.
- Las mediciones no prueban formalmente complejidad asintótica ni describen toda instancia posible.

## Limitaciones observadas

- Puntos con timeout: 5; omitidos preventivamente: 0; fallidos: 0.
- Las variantes exponenciales V2 y V3 no se someten a volúmenes masivos. El tamaño máximo configurado limita el espacio de búsqueda antes de ejecutar.
- Los valores de tracemalloc excluyen memoria nativa de extensiones y no sustituyen RSS físico.

## Reproducción

```powershell
.\.venv\Scripts\python.exe -B -m ruta.pruebas_estres --salida resultados_estres --semilla 20261206 --repeticiones 3 --timeout-seconds 10
```
