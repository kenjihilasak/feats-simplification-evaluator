# 02 · Datasets

Bancos en inglés. SimpEval 2022 es la prueba general. SimpEval PAST es el conjunto de entrenamiento humano usado por FEATS, SIMPLE y la etapa final de REFeREE.

| Dataset | Entrada → elegibles | Qué mide | Archivos para revisar |
|---|---:|---|---|
| **SimpEval PAST** | 2.400 salidas: 100 originales × 24 sistemas | Cinco ratings humanos 0–100 por salida, más sus z-scores | [CSV original](../../data/sources/simpeval-past/simpeval_past.csv) |
| **SimpEval 2022** | 360 candidatos, 60 originales | Calidad global | [CSV con notas humanas](../../data/sources/simpeval-2022/simpeval_2022.csv) · [Resultados](04_results_tracker.md#segment-level--simpeval-2022-comparación-previa) |
| **Simplicity-DA** | 600 → 434 candidatos | Significado, fluidez y simplicidad | [CSV con notas humanas](../../data/sources/simplicity-da/simplicity_DA.csv) |
| **Human-Likert** | 367 → 252 candidatos | Significado, fluidez y simplicidad | [CSV con notas humanas](../../data/sources/human-likert/questeval_simplification_likert_ratings.csv) |
| **Structural Simplicity** | 1.750 → 1.275 candidatos | Significado, gramaticalidad y simplicidad general y estructural | [CSV con notas humanas](../../data/sources/structural-simplicity/structural_simplicity.csv) |
| **Med-EASi** | 1.893 → 1.892 pares | Si el scorer prefiere la dirección experto → público general | [train CSV](../../data/sources/med-easi/med-train.csv) · [validation CSV](../../data/sources/med-easi/med-validation.csv) · [test CSV](../../data/sources/med-easi/med-test.csv) |

**Partición de FEATS de SimpEval PAST.** 80 originales (1.920 salidas) para ajuste y 20 originales (480 salidas) para desarrollo. La partición se hace por original con semilla 17. En cada salida, FEATS usa la media de los cinco z-scores de los ratings humanos. [El archivo de ratings ASSET](../../data/sources/simpeval-asset/human_ratings.csv) es otro conjunto, no el usado para entrenar este checkpoint. [Train](../../../phase7_feats_training/runs/pipeline_v1/human_stage/data/train.jsonl) · [Dev](../../../phase7_feats_training/runs/pipeline_v1/human_stage/data/dev.jsonl). AssetAnn e iDEM quedan [Pending] para Phase 8. [Plan del proyecto](../../../docs/feats-finetuning-pipeline.md)

[Manifiesto de fuentes y sumas SHA-256](../../data/sources/manifest.json)

[03 · Modelos y baselines](03_models_and_baselines.md)
