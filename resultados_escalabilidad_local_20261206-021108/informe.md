# Informe de escalabilidad

- Fecha: 2026-12-06T02:11:29-05:00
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
| auditoria_exacta | n | 16 | 16 | 8 | 0 | 0.0 | 0.212900 | 0.208800-0.213500 | 6424 |
| auditoria_exacta | n | 32 | 32 | 8 | 0 | 0.0 | 0.542700 | 0.492700-0.550100 | 6552 |
| auditoria_exacta | n | 48 | 48 | 8 | 0 | 0.0 | 0.947300 | 0.803200-1.038300 | 6712 |
| auditoria_exacta | n | 64 | 64 | 8 | 0 | 0.0 | 0.773300 | 0.769100-0.773800 | 6808 |
| auditoria_exacta | n | 80 | 80 | 8 | 0 | 0.0 | 0.981900 | 0.981300-0.992000 | 7032 |
| auditoria_exacta | r | 4 | 32 | 4 | 0 | 0.0 | 0.042500 | 0.041700-0.043200 | 792 |
| auditoria_exacta | r | 6 | 32 | 6 | 0 | 0.0 | 0.106000 | 0.104000-0.175500 | 1944 |
| auditoria_exacta | r | 8 | 32 | 8 | 0 | 0.0 | 0.349400 | 0.348800-0.354600 | 6552 |
| auditoria_exacta | r | 10 | 32 | 10 | 0 | 0.0 | 1.297700 | 1.274200-1.435900 | 27320 |
| auditoria_exacta | r | 12 | 32 | 12 | 0 | 0.0 | 2.595100 | 2.432900-2.603800 | 110872 |
| auditoria_voraz | n | 16 | 16 | 8 | 0 | 0.0 | 0.039900 | 0.038900-0.041500 | 656 |
| auditoria_voraz | n | 32 | 32 | 8 | 0 | 0.0 | 0.063200 | 0.060100-0.068300 | 784 |
| auditoria_voraz | n | 48 | 48 | 8 | 0 | 0.0 | 0.081100 | 0.064400-0.088600 | 944 |
| auditoria_voraz | n | 64 | 64 | 8 | 0 | 0.0 | 0.056200 | 0.056200-0.056500 | 1040 |
| auditoria_voraz | n | 80 | 80 | 8 | 0 | 0.0 | 0.073300 | 0.073000-0.073800 | 1264 |
| auditoria_voraz | r | 4 | 32 | 4 | 0 | 0.0 | 0.042000 | 0.037800-0.042100 | 784 |
| auditoria_voraz | r | 6 | 32 | 6 | 0 | 0.0 | 0.051100 | 0.050900-0.053800 | 784 |
| auditoria_voraz | r | 8 | 32 | 8 | 0 | 0.0 | 0.066800 | 0.063400-0.069300 | 784 |
| auditoria_voraz | r | 10 | 32 | 10 | 0 | 0.0 | 0.047500 | 0.046900-0.067300 | 1208 |
| auditoria_voraz | r | 12 | 32 | 12 | 0 | 0.0 | 0.043300 | 0.043000-0.043800 | 1460 |
| mochila | B | 20 | 40 | 0 | 20 | 0.0 | 0.067700 | 0.066200-0.072500 | 8868 |
| mochila | B | 40 | 40 | 0 | 40 | 0.0 | 0.126200 | 0.126000-0.127800 | 17860 |
| mochila | B | 80 | 40 | 0 | 80 | 0.0 | 0.233400 | 0.230800-0.235100 | 30788 |
| mochila | B | 160 | 40 | 0 | 160 | 0.0 | 0.468500 | 0.467400-0.476100 | 96260 |
| mochila | B | 320 | 40 | 0 | 320 | 0.0 | 0.978700 | 0.922800-1.838500 | 215996 |
| mochila | n | 16 | 16 | 0 | 80 | 0.0 | 0.093600 | 0.093400-0.097000 | 12476 |
| mochila | n | 32 | 32 | 0 | 80 | 0.0 | 0.185800 | 0.185700-0.187400 | 23764 |
| mochila | n | 48 | 48 | 0 | 80 | 0.0 | 0.281800 | 0.280000-0.284800 | 38596 |
| mochila | n | 64 | 64 | 0 | 80 | 0.0 | 0.383400 | 0.382000-0.383400 | 60484 |
| mochila | n | 80 | 80 | 0 | 80 | 0.0 | 0.472900 | 0.470600-0.474000 | 66316 |
| variante_1 | n | 16 | 16 | 8 | 0 | 0.0 | 0.077200 | 0.076400-0.077300 | 1248 |
| variante_1 | n | 32 | 32 | 8 | 0 | 0.0 | 0.103900 | 0.099600-0.104400 | 1344 |
| variante_1 | n | 48 | 48 | 8 | 0 | 0.0 | 0.147100 | 0.146300-0.148700 | 1504 |
| variante_1 | n | 64 | 64 | 8 | 0 | 0.0 | 0.198900 | 0.195100-0.199600 | 1600 |
| variante_1 | n | 80 | 80 | 8 | 0 | 0.0 | 0.198100 | 0.197500-0.198300 | 1824 |
| variante_2 | B | 12 | 16 | 6 | 12 | 0.0 | 2.354200 | 2.345300-2.469900 | 334760 |
| variante_2 | B | 24 | 16 | 6 | 24 | 0.0 | 8.078600 | 8.005500-8.280500 | 1162016 |
| variante_2 | B | 36 | 16 | 6 | 36 | 0.0 | 12.800600 | 12.714000-13.162900 | 2026328 |
| variante_2 | B | 48 | 16 | 6 | 48 | 0.0 | 18.076300 | 17.732500-18.223000 | 3130896 |
| variante_2 | B | 60 | 16 | 6 | 60 | 0.0 | 32.240300 | 31.699700-32.520500 | 5256840 |
| variante_2 | n | 8 | 8 | 6 | 36 | 0.0 | 1.843700 | 1.842100-1.853200 | 214448 |
| variante_2 | n | 12 | 12 | 6 | 36 | 0.0 | 6.185200 | 6.089300-6.387200 | 902600 |
| variante_2 | n | 16 | 16 | 6 | 36 | 0.0 | 15.316000 | 15.293300-16.414200 | 2216360 |
| variante_2 | n | 20 | 20 | 6 | 36 | 0.0 | 11.671000 | 11.635400-11.683200 | 1803232 |
| variante_2 | n | 24 | 24 | 6 | 36 | 0.0 | 32.881300 | 32.341300-33.894900 | 4766736 |
| variante_2 | r | 2 | 16 | 2 | 36 | 0.0 | 1.681100 | 1.644700-1.806400 | 104556 |
| variante_2 | r | 3 | 16 | 3 | 36 | 0.0 | 4.027100 | 3.951600-4.045700 | 457216 |
| variante_2 | r | 4 | 16 | 4 | 36 | 0.0 | 2.261500 | 2.246700-2.281600 | 221472 |
| variante_2 | r | 5 | 16 | 5 | 36 | 0.0 | 7.657700 | 7.419200-7.823000 | 1176160 |
| variante_2 | r | 6 | 16 | 6 | 36 | 0.0 | 14.315600 | 14.156600-14.566400 | 2455168 |
| variante_3 | B | 10 | 10 | 0 | 10 | 0.4 | 2.719500 | 2.714200-2.742600 | 9041 |
| variante_3 | B | 20 | 10 | 0 | 20 | 0.4 | 18.991700 | 18.908400-18.995000 | 9689 |
| variante_3 | B | 30 | 10 | 0 | 30 | 0.4 | 38.374200 | 38.224600-38.588900 | 9664 |
| variante_3 | B | 40 | 10 | 0 | 40 | 0.4 | 43.487800 | 43.292300-43.835200 | 9601 |
| variante_3 | B | 50 | 10 | 0 | 50 | 0.4 | 45.268300 | 45.108900-45.664600 | 9697 |
| variante_3 | densidad | 0.25 | 10 | 0 | 20 | 0.24444444444444444 | 8.687300 | 8.621700-8.697400 | 9121 |
| variante_3 | densidad | 0.4 | 10 | 0 | 20 | 0.4 | 14.018200 | 13.737300-14.029900 | 9673 |
| variante_3 | densidad | 0.6 | 10 | 0 | 20 | 0.6 | 11.568700 | 11.542400-11.610500 | 9305 |
| variante_3 | densidad | 0.8 | 10 | 0 | 20 | 0.8 | 22.581200 | 22.343500-22.696900 | 10105 |
| variante_3 | densidad | 1.0 | 10 | 0 | 20 | 1.0 | 18.910500 | 18.774800-19.040300 | 10193 |
| variante_3 | n | 6 | 6 | 0 | 20 | 0.4 | 1.391100 | 1.378800-1.395900 | 8280 |
| variante_3 | n | 8 | 8 | 0 | 20 | 0.39285714285714285 | 6.803800 | 6.772200-7.006700 | 21121 |
| variante_3 | n | 10 | 10 | 0 | 20 | 0.4 | 12.698200 | 12.553500-12.701200 | 44945 |
| variante_3 | n | 12 | 12 | 0 | 20 | 0.3939393939393939 | 30.619500 | 30.582500-31.164200 | 37537 |
| variante_3 | n | 14 | 14 | 0 | 20 | 0.3956043956043956 | 84.450700 | 83.937700-84.687200 | 27224 |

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
