# `pipeline_v1` English milestone plan

## Scope

Build the grouped nine-axis data contract, smoke-test the five requested backbones on one L40S each, and exercise S1/SimpEval evaluation end to end. This milestone does not launch the 5K/10K × three-seed production runs.

## Frozen inputs and leakage policy

- Join `milestone_10k_v2.jsonl` to `source_quality.jsonl` for easy/difficult decisions and recorded original cleanups.
- Use `positives_v2.jsonl`; the historical positives file is accepted only as provenance-tracked fallback for the old all-axis smoke sample.
- In normal mode combine rule-based OMIT/SYN/EXPL with `llm_graded_full` MEANING/FLUENCY/MOD/ILLOC, and discover COMP/SYNT when their files appear.
- Ignore degradation-file targets and map level names through the experiment config.
- Refuse output after any exact normalized or word-set Jaccard ≥0.8 match against `evaluation_originals_v3`.
- Keep all members of a `(positive_id, axis)` group together when applying seeded caps or smoke sampling.

## Training

- E5: variant B, full fine-tuning, mean pooling, nine heads, row-axis loss only.
- ezjev, Gemma, Llama, Octen: variant A, NF4 QLoRA r16/alpha32, last-token pooling, shared head.
- Objective: sigmoid-scale MSE plus margin-0.1 within-group ranking loss.
- Select the best checkpoint by mean within-group dev Kendall tau; record per-axis tau, throughput, and peak allocated GPU memory.
- Smoke: one seed, up to 2,000 complete-group training rows, one epoch for decoder models. Production: 5K and 10K original curves, three seeds, only after smoke review.

## Evaluation

- Join submitted English S1 exports to hidden keys and item text, including `s1_items_comp_synt.jsonl`; report pairwise agreement and within-item Kendall tau by axis.
- On SimpEval 2022, correlate every axis and their mean with overall human ratings using Pearson and Kendall statistics, with bootstrap intervals sampled by original.
- Reuse available Phase 7/Phase 5 baseline predictions by evaluation ID. Evaluation artifacts live under the ignored run root.

## Stop/go gates

All unit tests pass; the overlap gate passes; all five smoke jobs write a best checkpoint and complete `run.json`; the evaluation job reads all five checkpoints and writes scored S1/SimpEval rows. Only then estimate the full 30-run GPU budget and consider production submission.
