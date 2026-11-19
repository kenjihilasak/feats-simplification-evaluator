# `pipeline_v1` smoke report

This report covers plumbing and memory/throughput smoke tests only. Model-quality numbers from these tiny, incomplete-axis runs are not substantive.

## Data

The all-axis smoke inputs provide all nine axes, including the newly arrived COMP/SYNT files. The built smoke dataset has 4,733 rows in 1,565 complete groups: COMP 24, EXPL 6, FLUENCY 2,177, ILLOC 21, MEANING 1,549, MOD 390, OMIT 26, SYN 20, and SYNT 520. The exact/Jaccard leakage gate passed against 17,344 frozen evaluation originals.

Targets are taken from the configured level mapping, never from the legacy `target_score` field. Recorded Wikipedia cleanup text is shown to the model while the raw original remains in provenance. Strategy-neutral rows use source-quality easy decisions or normalized character similarity ≥0.9 and are capped so they are at most 10% of an axis.

## Backbone smoke results

| Backbone | Mode / head | Train rows | sec / 1K rows | Peak GPU GiB | Best dev tau | Status |
|---|---|---:|---:|---:|---:|---|
| E5 multilingual-large | full / B | 2,000 | 4.58 | 9.38 | 0.842 | complete |
| ezjev-4b-s3 | QLoRA / A | 2,000 | 72.97 | 26.48 | 0.823 | complete |
| Gemma-3-12B-it | QLoRA / A | 2,000 | 170.71 | 25.34 | 0.591 | complete |
| Llama-3.1-8B-Instruct | QLoRA / A | — | — | — | — | blocked: cached credential receives HF 403 |
| Octen-Embedding-8B | QLoRA / A | 2,000 | 75.59 | 20.01 | 0.915 | complete |

Throughput is timed training/evaluation work after model loading. E5 processed eight epochs before its best checkpoint; decoder rows are one epoch. Peak memory is PyTorch allocated memory, not total process memory. The first Gemma attempt exposed an incorrect text-only prefix load; the successful run loads the quantized multimodal base, extracts `language_model`, and discards the vision modules before adding LoRA.

## Evaluation plumbing

The evaluation joins the downloaded submitted S1 records to their hidden keys rather than treating synthetic intended levels as human judgments. It scores each SimpEval pair on all nine axes, reports the nine individual correlations and their mean, bootstraps by original, and joins the available cached baselines by evaluation ID.

Per-backbone × axis S1 and SimpEval tables are populated from `runs/pipeline_v1/evaluation/results.json`. Llama is absent until the configured Hugging Face account is granted access to the gated repository.

## Data-size curve and production projection

The materialized 5K and 10K previews contain 54,583 and 66,192 train rows respectively; their dev counts are identical. These previews contain seven full axes because production COMP/SYNT files are not yet present.

Using measured throughput, eight E5 epochs, one decoder epoch, three seeds, and Octen throughput as the explicitly labelled Llama estimate gives **43.4 GPU-hours** for the currently materialized 5K + 10K curves: E5 3.7, ezjev 7.3, Gemma 17.2, Octen 7.6, and estimated Llama 7.6. This is a lower bound until full COMP/SYNT counts arrive. A conservative ceiling where all nine axes hit the 20,000-row cap at both sizes is 129.5 GPU-hours under the same assumptions. No production run was submitted.
