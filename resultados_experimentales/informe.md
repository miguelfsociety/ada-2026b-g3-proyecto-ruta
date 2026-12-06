# Informe de experimentos de complejidad

- Fecha de ejecución: 2026-12-05T18:52:26-05:00
- Python: 3.12.10
- Matplotlib: 3.11.2
- Plataforma: Windows-11-10.0.26300-SP0
- Semilla base: `20261205`
- Repeticiones medidas por tamaño: 5; calentamientos: 1.
- Las instancias se generaron en memoria antes de medir. El CSV registra por separado el tiempo de generación; no se incluyeron archivos ni impresión.
- Unidad de las mediciones: milisegundos de `time.perf_counter()`.
- Las líneas de referencia de las gráficas son cocientes teóricos normalizados a 1 en el primer tamaño, sobre un eje secundario sin unidad. No son tiempos medidos ni se presentan como tales.

## Resultados resumidos

| Experimento | n | Mediana (ms) | Q1–Q3 (ms) | Referencia teórica (operaciones) |
|---|---:|---:|---:|---:|
| aceleracion | 16 | 0.092400 | 0.091000–0.095100 | 1280 |
| aceleracion | 32 | 0.173800 | 0.173800–0.175100 | 2560 |
| aceleracion | 48 | 0.288500 | 0.273700–0.335000 | 3840 |
| aceleracion | 64 | 0.353200 | 0.352700–0.355400 | 5120 |
| aceleracion | 80 | 0.435900 | 0.433300–0.439600 | 6400 |
| auditoria_exacta | 16 | 0.086400 | 0.085800–0.087400 | 4096 |
| auditoria_exacta | 32 | 0.397400 | 0.395900–0.397500 | 8192 |
| auditoria_exacta | 48 | 0.510500 | 0.509000–0.510800 | 12288 |
| auditoria_exacta | 64 | 0.726500 | 0.722100–0.727500 | 16384 |
| auditoria_exacta | 80 | 0.941400 | 0.941100–0.947700 | 20480 |
| auditoria_voraz | 16 | 0.017700 | 0.017300–0.018600 | 1024 |
| auditoria_voraz | 32 | 0.030000 | 0.029800–0.032000 | 2048 |
| auditoria_voraz | 48 | 0.042400 | 0.042000–0.042500 | 3072 |
| auditoria_voraz | 64 | 0.055900 | 0.055800–0.058100 | 4096 |
| auditoria_voraz | 80 | 0.068700 | 0.068700–0.069000 | 5120 |
| variante_2 | 8 | 1.186500 | 1.164400–1.194000 | 18944 |
| variante_2 | 12 | 6.988600 | 6.962100–7.056400 | 28416 |
| variante_2 | 16 | 19.876100 | 19.778400–23.160000 | 37888 |
| variante_2 | 20 | 24.915900 | 24.795700–24.942100 | 47360 |
| variante_2 | 24 | 47.006900 | 45.343900–47.199300 | 56832 |
| variante_3 | 6 | 1.808600 | 1.807800–1.817100 | 768 |
| variante_3 | 8 | 5.717200 | 5.714300–5.766400 | 4864 |
| variante_3 | 10 | 20.560300 | 20.313400–20.784000 | 28672 |
| variante_3 | 12 | 100.884700 | 100.189800–106.657800 | 155648 |
| variante_3 | 14 | 71.999200 | 71.728800–72.651100 | 819200 |

## Metodología y gráficas

### aceleracion

La DP de aceleración mide n variable con B′ controlado. La referencia usa n·B′; la tabla completa y la reconstrucción forman parte de la llamada medida.

![aceleracion](aceleracion.png)

### auditoria_voraz

La cobertura clásica mide n interacciones con r=8 y densidad de cobertura controlada. Su cota documentada es O(n·r·min(n,r)); dado que n≥r en este experimento, la referencia se reduce a O(n·r²).

![auditoria_voraz](auditoria_voraz.png)

### auditoria_exacta

La DP de auditoría mide la misma instancia de cobertura que el voraz. Con r=8 fijo, recorre máscaras y transiciones según Θ(n·2ʳ).

![auditoria_exacta](auditoria_exacta.png)

### variante_2

La Variante 2 mide la DP conjunta con B=36 y r=6 constantes. O(n·(B+1)·2ʳ) es una cota superior de tiempo; la implementación usa diccionarios de estados alcanzables y cuatro acciones.

![variante_2](variante_2.png)

### variante_3

La Variante 3 mide la enumeración exacta de aceleraciones para DAGs con densidad objetivo 0.40; m real se registra por tamaño. La referencia teórica es O(2ⁿ·(n+m)). El código evita evaluar la ruta crítica de selecciones que exceden el presupuesto. En esta semilla, n=12 tiene 1,650 selecciones factibles y n=14 tiene 722; por eso la mediana medida cambia de 100.885 ms a 71.999 ms aunque la referencia teórica aumenta. Los tamaños se limitan a n≤14.

![variante_3](variante_3.png)

## Observaciones de estos datos

- aceleracion: para n=16→80, la mediana cambió de 0.092 ms a 0.436 ms.
- auditoria_exacta: para n=16→80, la mediana cambió de 0.086 ms a 0.941 ms.
- auditoria_voraz: para n=16→80, la mediana cambió de 0.018 ms a 0.069 ms.
- variante_2: para n=8→24, la mediana cambió de 1.187 ms a 47.007 ms.
- variante_3: para n=6→14, la mediana cambió de 1.809 ms a 71.999 ms.
- V3: calculó la ruta crítica para 1,650 de 4,096 subconjuntos con n=12 y para 722 de 16,384 con n=14. Esto ayuda a explicar la variación de tiempos bajo el mismo presupuesto, pero no cambia la cota del peor caso.

## Limitaciones

- Las mediciones no tienen que crecer monótonamente. En V3 se examinan todos los subconjuntos, pero solo los factibles evalúan la ruta crítica; la fracción factible depende de los costos aleatorios y del presupuesto. Los conteos de esta ejecución se muestran arriba.
- Son mediciones de una máquina y una ejecución; el entorno, el intérprete, el recolector y la carga del sistema afectan los tiempos.
- Las instancias son sintéticas y deterministas para una semilla y versión de Python dadas. No representan todos los casos posibles.
- En V2 la tabla dispersa puede explorar muchos menos estados que la cota densa; el CSV registra la fórmula teórica, no un contador de operaciones.
- En V3 se evita superar n=14 para mantener un tiempo razonable. La densidad objetivo se mantiene, pero m cambia con n.
- La tendencia empírica no demuestra formalmente una complejidad asintótica; las cotas se justifican por la implementación y el análisis del código.

## Reproducción

```powershell
.\.venv\Scripts\python.exe -m ruta.experimentos --salida resultados_experimentales --semilla 20261205 --repeticiones 5
```

Archivos PNG verificados: aceleracion.png, auditoria_voraz.png, auditoria_exacta.png, variante_2.png, variante_3.png.
