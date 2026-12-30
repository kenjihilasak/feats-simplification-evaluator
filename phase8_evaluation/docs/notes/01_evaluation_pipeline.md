# 01 · Flujo de evaluación

1. **Preparar.** `prepare.py` asigna un ID a cada par y marca originales con Jaccard ≥ 0,8 frente al entrenamiento o desarrollo de FEATS. [Script](../../prepare.py)
2. **Puntuar.** Phase 7 aporta el checkpoint congelado de FEATS y Phase 5 ejecuta los cuatro baselines sobre los mismos pares. [Scorer](../../score_feats.py) · [Configuración](../../papers_en_v1.json)
3. **Validar y comparar.** Se comprueban IDs y hashes. El informe calcula Pearson y Kendall τ-b con 1.000 remuestreos por original. En Med-EASi cuenta cuántas veces la simplificación puntúa más alto que el par invertido. [Validador](../../../phase5_external_metrics/src/validate_run.py) · [Informe](../../report.py)

[Comandos para ejecutar la fase](../../README.md) · [02 · Datasets](02_datasets.md)
