# Informe de escalabilidad

- Fecha: 2026-12-06T01:02:14-05:00
- Python: 3.12.10
- Matplotlib: 3.11.2
- Plataforma: Windows-11-10.0.26300-SP0
- Semilla base: 20261206
- Repeticiones por punto: 5
- Calentamiento: una ejecución antes de las repeticiones.
- Generación fuera del cronómetro; `time.perf_counter()` mide solo la llamada.
- Memoria: pico de `tracemalloc` medido en una llamada separada.
- Las referencias teóricas son normalizadas y no son tiempos medidos.

## Controles V1 independientes

| n | r | Voraz ponderado | Óptimo por enumeración | Cobertura |
|---:|---:|---:|---:|---|
| 8 | 5 | 4 | 4 | sí |
| 10 | 6 | 4 | 4 | sí |
| 12 | 6 | 2 | 2 | sí |

## Resumen por variable

| Familia | Variable | Valor | n | r | B | Densidad | Mediana ms | Q1-Q3 ms | Pico memoria mediana bytes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| auditoria_exacta | n | 16 | 16 | 8 | 0 | 0.0 | 0.123800 | 0.123600-0.124600 | 6424 |
| auditoria_exacta | n | 32 | 32 | 8 | 0 | 0.0 | 0.297100 | 0.297100-0.300000 | 6552 |
| auditoria_exacta | n | 48 | 48 | 8 | 0 | 0.0 | 0.585600 | 0.581500-0.588600 | 6712 |
| auditoria_exacta | n | 64 | 64 | 8 | 0 | 0.0 | 0.730100 | 0.729600-0.734600 | 6808 |
| auditoria_exacta | n | 80 | 80 | 8 | 0 | 0.0 | 0.926000 | 0.924400-0.930800 | 7032 |
| auditoria_exacta | r | 4 | 32 | 4 | 0 | 0.0 | 0.040600 | 0.040000-0.040700 | 792 |
| auditoria_exacta | r | 6 | 32 | 6 | 0 | 0.0 | 0.098600 | 0.098400-0.098700 | 1944 |
| auditoria_exacta | r | 8 | 32 | 8 | 0 | 0.0 | 0.327000 | 0.326900-0.328900 | 6552 |
| auditoria_exacta | r | 10 | 32 | 10 | 0 | 0.0 | 1.184100 | 1.163400-1.186700 | 27320 |
| auditoria_exacta | r | 12 | 32 | 12 | 0 | 0.0 | 2.657300 | 2.537400-2.817700 | 110872 |
| auditoria_voraz | n | 16 | 16 | 8 | 0 | 0.0 | 0.020000 | 0.019300-0.021500 | 656 |
| auditoria_voraz | n | 32 | 32 | 8 | 0 | 0.0 | 0.029900 | 0.029800-0.030200 | 784 |
| auditoria_voraz | n | 48 | 48 | 8 | 0 | 0.0 | 0.042400 | 0.042300-0.042500 | 944 |
| auditoria_voraz | n | 64 | 64 | 8 | 0 | 0.0 | 0.053000 | 0.052900-0.053100 | 1040 |
| auditoria_voraz | n | 80 | 80 | 8 | 0 | 0.0 | 0.070000 | 0.069700-0.071300 | 1264 |
| auditoria_voraz | r | 4 | 32 | 4 | 0 | 0.0 | 0.026500 | 0.026300-0.026600 | 784 |
| auditoria_voraz | r | 6 | 32 | 6 | 0 | 0.0 | 0.029300 | 0.029100-0.029600 | 784 |
| auditoria_voraz | r | 8 | 32 | 8 | 0 | 0.0 | 0.033500 | 0.032400-0.035100 | 784 |
| auditoria_voraz | r | 10 | 32 | 10 | 0 | 0.0 | 0.034900 | 0.034700-0.035100 | 1208 |
| auditoria_voraz | r | 12 | 32 | 12 | 0 | 0.0 | 0.037600 | 0.037400-0.037900 | 1460 |
| mochila | B | 20 | 40 | 0 | 20 | 0.0 | 0.072900 | 0.071200-0.073400 | 8868 |
| mochila | B | 40 | 40 | 0 | 40 | 0.0 | 0.136100 | 0.133500-0.137500 | 17860 |
| mochila | B | 80 | 40 | 0 | 80 | 0.0 | 0.249400 | 0.247200-0.250100 | 30788 |
| mochila | B | 160 | 40 | 0 | 160 | 0.0 | 0.489400 | 0.483500-0.505600 | 96260 |
| mochila | B | 320 | 40 | 0 | 320 | 0.0 | 0.892800 | 0.873000-0.905200 | 215996 |
| mochila | n | 16 | 16 | 0 | 80 | 0.0 | 0.100300 | 0.095100-0.105500 | 12476 |
| mochila | n | 32 | 32 | 0 | 80 | 0.0 | 0.189000 | 0.188100-0.189300 | 23764 |
| mochila | n | 48 | 48 | 0 | 80 | 0.0 | 0.296200 | 0.293200-0.299400 | 38596 |
| mochila | n | 64 | 64 | 0 | 80 | 0.0 | 0.400100 | 0.398300-0.400700 | 60484 |
| mochila | n | 80 | 80 | 0 | 80 | 0.0 | 0.490800 | 0.489600-0.494300 | 66316 |
| variante_1 | n | 16 | 16 | 8 | 0 | 0.0 | 0.076500 | 0.075700-0.077300 | 1248 |
| variante_1 | n | 32 | 32 | 8 | 0 | 0.0 | 0.103700 | 0.102800-0.104600 | 1344 |
| variante_1 | n | 48 | 48 | 8 | 0 | 0.0 | 0.151400 | 0.151300-0.151700 | 1504 |
| variante_1 | n | 64 | 64 | 8 | 0 | 0.0 | 0.202800 | 0.202100-0.202900 | 1600 |
| variante_1 | n | 80 | 80 | 8 | 0 | 0.0 | 0.201100 | 0.201000-0.202500 | 1824 |
| variante_2 | B | 12 | 16 | 6 | 12 | 0.0 | 2.456700 | 2.380600-2.581300 | 334760 |
| variante_2 | B | 24 | 16 | 6 | 24 | 0.0 | 8.554900 | 8.409300-8.583300 | 1162016 |
| variante_2 | B | 36 | 16 | 6 | 36 | 0.0 | 13.341900 | 13.222400-13.579500 | 2026328 |
| variante_2 | B | 48 | 16 | 6 | 48 | 0.0 | 18.227700 | 18.141900-18.332400 | 3130896 |
| variante_2 | B | 60 | 16 | 6 | 60 | 0.0 | 31.084800 | 30.969200-31.586400 | 5256840 |
| variante_2 | n | 8 | 8 | 6 | 36 | 0.0 | 1.761600 | 1.761300-1.764100 | 214448 |
| variante_2 | n | 12 | 12 | 6 | 36 | 0.0 | 6.081600 | 5.943000-6.115600 | 902600 |
| variante_2 | n | 16 | 16 | 6 | 36 | 0.0 | 15.720000 | 15.448600-15.841700 | 2216360 |
| variante_2 | n | 20 | 20 | 6 | 36 | 0.0 | 11.533600 | 11.443600-11.685600 | 1803232 |
| variante_2 | n | 24 | 24 | 6 | 36 | 0.0 | 30.465400 | 30.328800-31.285600 | 4766736 |
| variante_2 | r | 2 | 16 | 2 | 36 | 0.0 | 1.690200 | 1.661500-1.697700 | 104556 |
| variante_2 | r | 3 | 16 | 3 | 36 | 0.0 | 4.091800 | 4.076200-4.093600 | 457216 |
| variante_2 | r | 4 | 16 | 4 | 36 | 0.0 | 2.331500 | 2.312800-2.333800 | 221472 |
| variante_2 | r | 5 | 16 | 5 | 36 | 0.0 | 7.498300 | 7.311700-7.547300 | 1176160 |
| variante_2 | r | 6 | 16 | 6 | 36 | 0.0 | 14.978400 | 14.793100-15.022800 | 2455168 |
| variante_3 | B | 10 | 10 | 0 | 10 | 0.4 | 2.710100 | 2.708200-2.723900 | 9041 |
| variante_3 | B | 20 | 10 | 0 | 20 | 0.4 | 19.459900 | 19.183100-19.904000 | 9689 |
| variante_3 | B | 30 | 10 | 0 | 30 | 0.4 | 38.228400 | 38.018900-38.487400 | 9664 |
| variante_3 | B | 40 | 10 | 0 | 40 | 0.4 | 43.466800 | 43.406700-43.750100 | 9601 |
| variante_3 | B | 50 | 10 | 0 | 50 | 0.4 | 46.115900 | 45.953200-46.249200 | 9697 |
| variante_3 | densidad | 0.25 | 10 | 0 | 20 | 0.24444444444444444 | 9.014900 | 8.991400-9.108700 | 9121 |
| variante_3 | densidad | 0.4 | 10 | 0 | 20 | 0.4 | 14.885700 | 14.583100-14.965600 | 9673 |
| variante_3 | densidad | 0.6 | 10 | 0 | 20 | 0.6 | 11.762900 | 11.746200-11.786000 | 9305 |
| variante_3 | densidad | 0.8 | 10 | 0 | 20 | 0.8 | 23.219600 | 23.142100-26.173800 | 10105 |
| variante_3 | densidad | 1.0 | 10 | 0 | 20 | 1.0 | 19.218700 | 19.120600-19.219200 | 10193 |
| variante_3 | n | 6 | 6 | 0 | 20 | 0.4 | 1.414700 | 1.409000-1.462500 | 8280 |
| variante_3 | n | 8 | 8 | 0 | 20 | 0.39285714285714285 | 6.881900 | 6.858700-6.889700 | 21121 |
| variante_3 | n | 10 | 10 | 0 | 20 | 0.4 | 12.845100 | 12.717900-12.861300 | 44945 |
| variante_3 | n | 12 | 12 | 0 | 20 | 0.3939393939393939 | 31.108300 | 31.088400-31.248900 | 37537 |
| variante_3 | n | 14 | 14 | 0 | 20 | 0.3956043956043956 | 88.980000 | 88.576900-89.152100 | 27224 |

## Gráficas

![auditoria_exacta_n](auditoria_exacta_n.png)
![auditoria_exacta_r](auditoria_exacta_r.png)
![auditoria_voraz_n](auditoria_voraz_n.png)
![auditoria_voraz_r](auditoria_voraz_r.png)
![mochila_B](mochila_B.png)
![mochila_n](mochila_n.png)
![variante_1_v1_n](variante_1_v1_n.png)
![variante_2_B](variante_2_B.png)
![variante_2_n](variante_2_n.png)
![variante_2_r](variante_2_r.png)
![variante_3_B](variante_3_B.png)
![variante_3_densidad](variante_3_densidad.png)
![variante_3_n](variante_3_n.png)

## Metodología y límites

- Mochila: tamaños de `n` con `B=80` y variación separada de `B` con `n=40`.
- Auditoría voraz clásica: variación de `n` con `r=8` y variación de `r` con `n=32`.
- Auditoría exacta: misma separación y límites máximos `r=12`, `n=80`.
- V1: pesos positivos no uniformes, `r=8`, variación de `n`; controles independientes pequeños verifican cobertura y óptimo por enumeración.
- V2: estados reales no son instrumentados; se reporta la cota superior y memoria separada.
- V3: máximo `n=14`, densidades 0.25-1.00, presupuesto 10-50 y conteos de subconjuntos.
- No se afirma complejidad asintótica a partir de las tendencias observadas.

## Reproducción

```powershell
.\.venv\Scripts\python.exe -m ruta.escalabilidad --salida resultados_escalabilidad --semilla 20261206 --repeticiones 5
```
