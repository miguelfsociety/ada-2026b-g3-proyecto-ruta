# Informe de escalabilidad

- Fecha: 2026-12-06T01:33:38-05:00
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
| auditoria_exacta | n | 16 | 16 | 8 | 0 | 0.0 | 0.119800 | 0.119600-0.120500 | 6424 |
| auditoria_exacta | n | 32 | 32 | 8 | 0 | 0.0 | 0.283300 | 0.282500-0.284200 | 6552 |
| auditoria_exacta | n | 48 | 48 | 8 | 0 | 0.0 | 0.558300 | 0.555800-0.567000 | 6712 |
| auditoria_exacta | n | 64 | 64 | 8 | 0 | 0.0 | 0.700400 | 0.699300-0.704500 | 6808 |
| auditoria_exacta | n | 80 | 80 | 8 | 0 | 0.0 | 0.889600 | 0.887000-0.890000 | 7032 |
| auditoria_exacta | r | 4 | 32 | 4 | 0 | 0.0 | 0.038000 | 0.037900-0.038000 | 792 |
| auditoria_exacta | r | 6 | 32 | 6 | 0 | 0.0 | 0.093100 | 0.093000-0.093300 | 1944 |
| auditoria_exacta | r | 8 | 32 | 8 | 0 | 0.0 | 0.315500 | 0.313600-0.328700 | 6552 |
| auditoria_exacta | r | 10 | 32 | 10 | 0 | 0.0 | 1.146000 | 1.131400-1.151900 | 27320 |
| auditoria_exacta | r | 12 | 32 | 12 | 0 | 0.0 | 2.384600 | 2.379100-2.495600 | 110872 |
| auditoria_voraz | n | 16 | 16 | 8 | 0 | 0.0 | 0.019100 | 0.018900-0.020400 | 656 |
| auditoria_voraz | n | 32 | 32 | 8 | 0 | 0.0 | 0.028600 | 0.028500-0.029300 | 784 |
| auditoria_voraz | n | 48 | 48 | 8 | 0 | 0.0 | 0.040900 | 0.040800-0.040900 | 944 |
| auditoria_voraz | n | 64 | 64 | 8 | 0 | 0.0 | 0.050800 | 0.050600-0.053900 | 1040 |
| auditoria_voraz | n | 80 | 80 | 8 | 0 | 0.0 | 0.067200 | 0.066400-0.069900 | 1264 |
| auditoria_voraz | r | 4 | 32 | 4 | 0 | 0.0 | 0.024800 | 0.024700-0.025000 | 784 |
| auditoria_voraz | r | 6 | 32 | 6 | 0 | 0.0 | 0.027100 | 0.027100-0.027500 | 784 |
| auditoria_voraz | r | 8 | 32 | 8 | 0 | 0.0 | 0.030600 | 0.030500-0.030600 | 784 |
| auditoria_voraz | r | 10 | 32 | 10 | 0 | 0.0 | 0.032200 | 0.032200-0.034900 | 1208 |
| auditoria_voraz | r | 12 | 32 | 12 | 0 | 0.0 | 0.035800 | 0.035700-0.036200 | 1460 |
| mochila | B | 20 | 40 | 0 | 20 | 0.0 | 0.072300 | 0.071200-0.074500 | 8868 |
| mochila | B | 40 | 40 | 0 | 40 | 0.0 | 0.139300 | 0.138800-0.140200 | 17860 |
| mochila | B | 80 | 40 | 0 | 80 | 0.0 | 0.254900 | 0.249600-0.256700 | 30788 |
| mochila | B | 160 | 40 | 0 | 160 | 0.0 | 0.497600 | 0.475000-0.510700 | 96260 |
| mochila | B | 320 | 40 | 0 | 320 | 0.0 | 0.841700 | 0.835400-0.844600 | 215996 |
| mochila | n | 16 | 16 | 0 | 80 | 0.0 | 0.101400 | 0.100500-0.114700 | 12476 |
| mochila | n | 32 | 32 | 0 | 80 | 0.0 | 0.196500 | 0.195700-0.198600 | 23764 |
| mochila | n | 48 | 48 | 0 | 80 | 0.0 | 0.279700 | 0.278200-0.282300 | 38596 |
| mochila | n | 64 | 64 | 0 | 80 | 0.0 | 0.380200 | 0.374900-0.381800 | 60484 |
| mochila | n | 80 | 80 | 0 | 80 | 0.0 | 0.479700 | 0.476800-0.510500 | 66316 |
| variante_1 | n | 16 | 16 | 8 | 0 | 0.0 | 0.075200 | 0.074400-0.077200 | 1248 |
| variante_1 | n | 32 | 32 | 8 | 0 | 0.0 | 0.102800 | 0.102200-0.102900 | 1344 |
| variante_1 | n | 48 | 48 | 8 | 0 | 0.0 | 0.143100 | 0.143000-0.143800 | 1504 |
| variante_1 | n | 64 | 64 | 8 | 0 | 0.0 | 0.190800 | 0.190500-0.191000 | 1600 |
| variante_1 | n | 80 | 80 | 8 | 0 | 0.0 | 0.266100 | 0.186100-0.329400 | 1824 |
| variante_2 | B | 12 | 16 | 6 | 12 | 0.0 | 2.350700 | 2.344700-2.390000 | 334760 |
| variante_2 | B | 24 | 16 | 6 | 24 | 0.0 | 8.255900 | 7.889600-8.351100 | 1162016 |
| variante_2 | B | 36 | 16 | 6 | 36 | 0.0 | 13.812300 | 13.712800-13.901700 | 2026328 |
| variante_2 | B | 48 | 16 | 6 | 48 | 0.0 | 18.696200 | 18.629700-18.719400 | 3130896 |
| variante_2 | B | 60 | 16 | 6 | 60 | 0.0 | 32.118700 | 31.886200-32.927500 | 5256840 |
| variante_2 | n | 8 | 8 | 6 | 36 | 0.0 | 1.754700 | 1.725600-1.762900 | 214448 |
| variante_2 | n | 12 | 12 | 6 | 36 | 0.0 | 5.909700 | 5.831300-6.087400 | 902600 |
| variante_2 | n | 16 | 16 | 6 | 36 | 0.0 | 14.784600 | 14.672800-15.136000 | 2216360 |
| variante_2 | n | 20 | 20 | 6 | 36 | 0.0 | 11.159500 | 11.059200-11.498800 | 1803232 |
| variante_2 | n | 24 | 24 | 6 | 36 | 0.0 | 30.725800 | 30.579600-31.886900 | 4766736 |
| variante_2 | r | 2 | 16 | 2 | 36 | 0.0 | 1.680300 | 1.664500-1.696900 | 104556 |
| variante_2 | r | 3 | 16 | 3 | 36 | 0.0 | 4.059700 | 4.034800-4.100000 | 457216 |
| variante_2 | r | 4 | 16 | 4 | 36 | 0.0 | 2.287600 | 2.276900-2.303800 | 221472 |
| variante_2 | r | 5 | 16 | 5 | 36 | 0.0 | 7.565800 | 7.470700-7.670600 | 1176160 |
| variante_2 | r | 6 | 16 | 6 | 36 | 0.0 | 15.003000 | 14.774800-15.116400 | 2455168 |
| variante_3 | B | 10 | 10 | 0 | 10 | 0.4 | 2.773500 | 2.771000-2.848400 | 9041 |
| variante_3 | B | 20 | 10 | 0 | 20 | 0.4 | 19.907100 | 19.380400-20.022000 | 9689 |
| variante_3 | B | 30 | 10 | 0 | 30 | 0.4 | 38.841700 | 38.666300-39.638700 | 9664 |
| variante_3 | B | 40 | 10 | 0 | 40 | 0.4 | 44.037500 | 43.343000-44.261200 | 9601 |
| variante_3 | B | 50 | 10 | 0 | 50 | 0.4 | 44.891100 | 44.508200-44.898400 | 9697 |
| variante_3 | densidad | 0.25 | 10 | 0 | 20 | 0.24444444444444444 | 9.315000 | 8.981300-9.401100 | 9121 |
| variante_3 | densidad | 0.4 | 10 | 0 | 20 | 0.4 | 14.455200 | 14.436000-14.507400 | 9673 |
| variante_3 | densidad | 0.6 | 10 | 0 | 20 | 0.6 | 11.964900 | 11.962900-12.149300 | 9305 |
| variante_3 | densidad | 0.8 | 10 | 0 | 20 | 0.8 | 23.937500 | 23.411600-24.065700 | 10105 |
| variante_3 | densidad | 1.0 | 10 | 0 | 20 | 1.0 | 19.536800 | 19.478000-19.568700 | 10193 |
| variante_3 | n | 6 | 6 | 0 | 20 | 0.4 | 1.434400 | 1.429600-1.436300 | 8280 |
| variante_3 | n | 8 | 8 | 0 | 20 | 0.39285714285714285 | 7.063800 | 7.033500-7.166300 | 21121 |
| variante_3 | n | 10 | 10 | 0 | 20 | 0.4 | 13.058900 | 12.951500-13.111600 | 44945 |
| variante_3 | n | 12 | 12 | 0 | 20 | 0.3939393939393939 | 31.979900 | 31.680900-32.272000 | 37537 |
| variante_3 | n | 14 | 14 | 0 | 20 | 0.3956043956043956 | 87.083400 | 86.191300-87.856300 | 27224 |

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
