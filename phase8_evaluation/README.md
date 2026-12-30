# Phase 8 — Frozen scorer evaluation

Compare FEATS and external baselines on aligned English benchmarks using
frozen checkpoints. Phase 5 produces the external predictions. Phase 7
provides the FEATS checkpoint and its original inference implementation.

| Benchmark | Human targets or evaluation signal |
|---|---|
| Simplicity-DA | Meaning, fluency, simplicity (human z-scores) |
| Human-Likert | Mean human rating by aspect and exact text pair |
| Structural Simplicity | Meaning, grammaticality, simplicity, structural simplicity |
| Med-EASi | Strict preference for expert-to-lay over the reversed pair |

The medical input uses all three CSVs from
[Med-EASi revision 10f8cb0](https://huggingface.co/datasets/cbasu/Med-EASi/tree/10f8cb0f25f8aa4d74723f8b625e894ccaae8d3d).
The local working copies live in [data/sources](data/sources/). The
[manifest](data/sources/manifest.json) records the repository-relative source
of each file and its SHA-256. In a fresh checkout, restore each CSV from the
listed archive path or pinned upstream URL before running the evaluation.
The main analysis excludes originals whose lowercased word sets have
Jaccard similarity ≥ 0.8 with a supplied FEATS train or development original.
Both directions of a medical pair are excluded together. Correlations are
Pearson and Kendall τ-b with percentile intervals from 1,000 original-level
bootstrap draws. For Med-EASi the sampling unit is the expert–lay pair.
SARI requires references and is outside this reference-free comparison.

## Reproduce the run

Run from the repository root. Set `training_src` to the Phase 7 source
directory containing the original `human_stage_common.py` used by the
checkpoint. The FEATS command uses the same PyTorch, PEFT and bitsandbytes
environment as the checkpoint's Phase 7 evaluation.

```bash
sources=phase8_evaluation/data/sources
run=phase8_evaluation/runs/papers_en_v1
p7=phase7_feats_training/runs/pipeline_v1

python phase8_evaluation/prepare.py \
  --simplicity-da "$sources/simplicity-da/simplicity_DA.csv" \
  --structural "$sources/structural-simplicity/structural_simplicity.csv" \
  --human-likert "$sources/human-likert/questeval_simplification_likert_ratings.csv" \
  --med "$sources"/med-easi/med-*.csv \
  --training "$p7"/{data_5k,human_stage/data}/{train,dev}.jsonl \
  --output "$run/inputs.jsonl"

python phase8_evaluation/score_feats.py --input "$run/inputs.jsonl" \
  --output "$run/feats.jsonl" --training-src "$training_src" \
  --checkpoint "$p7/human_stage/train/gemma_5k_seed29_lr2e-5/checkpoint" \
  --cache-dir cache/huggingface
```

For each of `simple_base`, `simple_large`, `lens_salsa` and `referee`, run
`phase5_external_metrics/src/run_external_metrics.py` and `validate_run.py`
with `--config phase8_evaluation/papers_en_v1.json --metric-alias <alias>`
in the corresponding [Phase 5 environment](../phase5_external_metrics/README.md).
Then run:

```bash
.venv-phase5-analysis/bin/python phase8_evaluation/report.py --run "$run"
```
