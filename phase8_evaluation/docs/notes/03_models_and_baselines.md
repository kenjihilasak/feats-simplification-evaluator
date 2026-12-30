# 03 · Modelos y baselines

## Checkpoints de Phase 8

| Scorer | Modelo y entrenamiento | Score nativo | Idioma en esta evaluación |
|---|---|---|---|
| **FEATS Gemma 5K + humano** | `google/gemma-3-12b-it`, checkpoint `gemma_5k_seed29_lr2e-5`. QLoRA sobre 5.000 originales con degradaciones sintéticas, seguido de ajuste con las 1.920 salidas de entrenamiento de SimpEval PAST para `OVERALL`. FEATS aprende la media de los cinco z-scores humanos. El prompt recibe eje, original y candidato. | `OVERALL` es una salida lineal sin límites fijos, ajustada a notas tipificadas. `MEANING` y `FLUENCY` aplican sigmoide en la escala 0–1. | Inglés. Esta corrida valida el checkpoint en EN. |
| **SIMPLE-base / large** | DeBERTa-v3-base y DeBERTa-v3-large como *cross-encoders*. Entrenamiento conjunto durante cinco épocas con 507.940 preferencias, 29.573 ejemplos adversarios y 2.400 salidas humanas de SimpEval PAST. Las cinco ratings por salida se agregan y se escalan a [−1, +1]. | μ de −1 a +1. La copia literal está anclada cerca de 0. σ > 0 estima la incertidumbre y se guarda por separado. | Inglés. Entrenamiento en simplificación de oraciones de noticias y Wikipedia. |
| **LENS-SALSA** | RoBERTa-large, checkpoint `davidheineman/lens-salsa`. Ajuste supervisado con anotaciones SALSA para predecir calidad de oraciones y ediciones. | El paquete multiplica por 100 el score interno. La escala nominal es 0–100. La salida se guarda sin recorte y puede salir de ese intervalo. | Inglés. El checkpoint se entrenó con datos de Wikipedia en inglés. |
| **REFeREE** | `microsoft/deberta-v3-base` con 13 cabezas lineales. Currículo supervisado: preentrenamiento con métricas sin referencia, entrenamiento con señales con y sin referencia y ajuste final con notas humanas. Para calidad global, el paper ajusta con SimpEval PAST y evalúa en SimpEval 2022. En Phase 5 usamos el checkpoint publicado y la cabeza global, índice 12. | Score lineal sin límites fijos. El backend guarda su valor bruto. | Inglés en el checkpoint y el runner usados aquí. |

[SimpEval PAST](../../data/sources/simpeval-past/simpeval_past.csv) · [Plan de entrenamiento FEATS](../../../docs/feats-finetuning-pipeline.md) · [Metadatos del checkpoint FEATS](../../../phase7_feats_training/runs/pipeline_v1/human_stage/train/gemma_5k_seed29_lr2e-5/checkpoint/model.json) · [SIMPLE](../../../internal_docs/papers-related/2612.06254v1.pdf) · [LENS-SALSA](https://aclanthology.org/2023.emnlp-main.211/) · [REFeREE](https://aclanthology.org/2024.lrec-main.1200/)

## Rangos observados en `papers_en_v1`

| Salida | Mínimo | Máximo | Filas |
|---|---:|---:|---:|
| FEATS OVERALL | −2,219 | 1,352 | 5.745 |
| FEATS MEANING | 0,099 | 0,780 | 1.961 |
| FEATS FLUENCY | 0,102 | 0,768 | 1.961 |
| SIMPLE-base μ | −1,000 | 0,968 | 6.503 |
| SIMPLE-large μ | −1,000 | 0,989 | 6.503 |
| LENS-SALSA | −239,503 | 99,954 | 6.503 |
| REFeREE | −2,717 | 1,505 | 6.503 |

Estos extremos están redondeados y se calcularon sobre las predicciones guardadas, antes del filtro del informe para los baselines. Los scores se comparan por su acuerdo con el mismo objetivo humano y sobre los mismos candidatos, usando Pearson o Kendall. La escala de un scorer se interpreta dentro de ese scorer.

[Predicciones de la corrida](../../runs/papers_en_v1/) · [Backends de Phase 5](../../../phase5_external_metrics/README.md)

## Otros comparadores

**SARI** es una métrica de 0–100 sin entrenamiento que usa referencias humanas y mide qué se añadió, conservó o eliminó. Nuestra implementación se ejecutó sobre SimpEval 2022 en inglés. **CoLA**, **NLI** y el **ratio de longitud** aportan señales diagnósticas en ese mismo conjunto. LENS con referencias, BERTScore y FKGL quedan [Pending] para `papers_en_v1`.

[SARI en SimpEval 2022](../../../phase5_external_metrics/src/score_sari_simpeval.py) · [04 · Resultados](04_results_tracker.md)
