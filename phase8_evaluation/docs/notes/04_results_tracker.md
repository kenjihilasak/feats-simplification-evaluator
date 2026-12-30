# 04 · Resultados

## Phase 8 · `papers_en_v1`

Cobertura registrada el **7 de diciembre de 2026**.

| Salida | Cobertura observada | Estado |
|---|---:|---|
| FEATS Gemma 5K + humano | 5.745 `OVERALL`; 1.961 `MEANING`; 1.961 `FLUENCY` | Done |
| SIMPLE-base | 6.503 filas validadas | Done |
| SIMPLE-large | 6.503 filas validadas | Done |
| LENS-SALSA | Archivo parcial | In Progress |
| REFeREE | [Pending] | [Pending] |
| Informe final de correlaciones y dirección médica | [Pending] | [Pending] |

[Predicciones FEATS](../../runs/papers_en_v1/feats_slurm.jsonl) · [Validación base](../../runs/papers_en_v1/metrics/simple_base/reports/validation.json) · [Validación large](../../runs/papers_en_v1/metrics/simple_large/reports/validation.json) · [Corrida](../../runs/papers_en_v1/)

## Segment-level · SimpEval 2022, comparación previa

360 candidatos de 60 originales; 888 comparaciones sin empate en las notas humanas.

| Scorer | Kendall τ-b | Pearson r | Acierto por pares |
|---|---:|---:|---:|
| FEATS OVERALL · Gemma 5K + humano | **0,354** | **0,571** | **71,3 %** |
| SIMPLE-large | 0,314 | 0,391 | 70,5 % |
| SIMPLE-base | 0,309 | 0,427 | 67,3 % |
| REFeREE | 0,296 | 0,489 | 67,2 % |
| LENS-SALSA | 0,260 | 0,379 | 66,9 % |
| SARI | 0,109 | 0,228 | 56,4 % |

[Predicciones FEATS y baselines](../../../phase7_feats_training/runs/pipeline_v1/human_stage/evaluation/gemma_5k_seed29_lr2e-5/simpeval_scored.jsonl) · [Predicciones SIMPLE](../../../phase5_external_metrics/runs/simple_simpeval_2022_v1/) · [Predicciones SARI](../../../phase5_external_metrics/runs/sari_simpeval_2022/simpeval_2022_sari.jsonl)

## System-level · evidencia previa de Phase 7

| Dataset / objetivo | Scorer | Pearson r por sistema |
|---|---|---:|
| Simplicity-DA / preservación del significado | FEATS MEANING v2, degradaciones graduadas | 0,97 |
| Simplicity-DA / preservación del significado | FEATS MEANING v1 | 0,02 |
| Simplicity-DA / preservación del significado | NLI bidireccional | 0,60 |
| Simplicity-DA / preservación del significado | LENS-SALSA | 0,88 |
| `papers_en_v1` | Protocolo por sistema [TBD] | [Pending] |

Para MEANING v2, Spearman por candidato fue **0,743** en Simplicity-DA (600) y **0,598** en Human-Likert (277).

[Informe de MEANING v2](../../../phase7_feats_training/docs/reports/meaning_v2.md)

## Añadir una corrida

| ID / fecha | Dataset y versión | Checkpoint / baselines | Unidad y N | Métrica e IC 95 % | Predicciones, informe y estado |
|---|---|---|---|---|---|
| [TBD] | [TBD] | [TBD] | [TBD] | [Pending] | [Pending] |

[05 · Versiones y próximos experimentos](05_feats_versions_roadmap.md)
