"""Proyecto Ruta — Análisis y Diseño de Algoritmos 2026-B, Grupo 3.

Solución base:
- Parte 1 (aceleración de la cadena): programación dinámica tipo Mochila 0/1.
- Parte 2 (cobertura de auditoría): algoritmo voraz de Cobertura de Conjuntos,
  con un método exacto de verificación para instancias pequeñas.

Variantes (punto 4.4):
- Variante 1 (cobertura ponderada): voraz de Chvátal con importancias y óptimo
  exacto de costo mínimo (auditoria.py).
- Variante 2 (presupuesto conjunto): cobertura de costo mínimo + aceleración
  óptima con lo que sobra (conjunto.py).
- Variante 3 (etapas en paralelo): ruta más larga en el DAG y aceleración
  exacta (serie-paralelo o fuerza bruta) y voraz (grafo.py).
"""

__version__ = "0.3.1"
