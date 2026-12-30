# `pipeline_v1` results (English)

23 November 2026. Results only; smoke tests are in `pipeline_v1.md` on the training branch.

## Summary

1. **Meaning works** on four rating sets. It is comparable to NLI on SimpEval 2022 and, for three of four models, higher on the two older sets. REFeREE and LENS-SALSA do not track meaning on SimpEval 2022.
2. **Fluency** works on the older sets, on the level of CoLA for the best model. On SimpEval 2022 it cannot be judged: annotators barely agree.
3. **Strategies are only partly captured.** Synonymy and Syntactic change follow human edit judgements, Explanation weakly. Omission and Modulation do not. No axis predicts how *good* the edits are, and REFeREE does as well or better on most strategies.
4. **Compression and Illocution** have no external human data.
5. **Overall quality:** synthetic training alone gives τ ≈ 0.14–0.19; with human ratings 0.354 (Gemma), significantly above LENS-SALSA and not distinguishable from REFeREE. In Gemma and ezjev the nine axes then nearly merge.

## 1. Results per axis

Kendall τ between each axis and its own human judgement. Synthetic-stage models, 10K, mean of 3 seeds. No difference in this section was tested for significance.

### Meaning and Fluency

| Axis | Human data (outputs) | E5 | ezjev | Gemma | Octen | NLI | CoLA | LENS-SALSA | REFeREE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Meaning | SimpEval 2022, 0–100 (355) | 0.30 | 0.32 | 0.29 | 0.31 | 0.33 | 0.02 | −0.03 | −0.08 |
| Meaning | SimpEval 2022, 1–5 (355) | 0.31 | 0.38 | 0.36 | 0.38 | 0.33 | 0.04 | −0.01 | −0.07 |
| Meaning | Simplicity-DA (596) | 0.43 | 0.52 | 0.55 | 0.54 | 0.46 | 0.37 | 0.40 | 0.29 |
| Meaning | Human-Likert (276) | 0.40 | 0.52 | 0.54 | 0.56 | 0.44 | 0.38 | 0.45 | 0.28 |
| Fluency | SimpEval 2022, 0–100 (355) | 0.06 | 0.05 | 0.09 | 0.03 | 0.03 | 0.08 | 0.04 | 0.02 |
| Fluency | SimpEval 2022, 1–5 (355) | 0.17 | 0.12 | 0.15 | 0.11 | 0.11 | 0.06 | 0.06 | 0.03 |
| Fluency | Simplicity-DA (596) | 0.48 | 0.49 | 0.54 | 0.53 | 0.21 | 0.56 | 0.50 | 0.39 |
| Fluency | Human-Likert (253) | 0.35 | 0.46 | 0.51 | 0.43 | 0.22 | 0.49 | 0.49 | 0.33 |

Agreement between annotators on SimpEval 2022 (mean τ between pairs): meaning 0.27–0.28, fluency 0.11–0.14.

### Strategies (SALSA edit annotations)

840 outputs, three annotators. *Net effect*: sum of the edit values in an output. *Edit quality*: mean value per edit, only for outputs where at least two annotators marked one. The last column is the agreement between annotators on net effect.

| Strategy | E5 | ezjev | Gemma | Octen | Edit quality (range over models) | Annotators |
|---|---:|---:|---:|---:|---:|---:|
| Synonymy | 0.31 | 0.28 | 0.25 | 0.29 | 0.02 to 0.08 | 0.58 |
| Syntactic change | 0.23 | 0.22 | 0.18 | 0.18 | 0.07 to 0.11 | 0.49 |
| Explanation | 0.15 | 0.11 | 0.10 | 0.21 | 0.05 to 0.12 | 0.43 |
| Omission | 0.07 | 0.05 | 0.08 | 0.07 | −0.04 to −0.01 | 0.37 |
| Modulation | −0.12 | 0.03 | 0.03 | −0.08 | 0.02 to 0.08 | 0.31 |
| Meaning (errors) | 0.34 | 0.32 | 0.32 | 0.32 | — | 0.38 |

On the 359 outputs with cached metrics (net effect):

| Strategy | E5 | ezjev | Gemma | Octen | REFeREE | LENS-SALSA |
|---|---:|---:|---:|---:|---:|---:|
| Synonymy | 0.27 | 0.25 | 0.21 | 0.24 | 0.35 | 0.25 |
| Syntactic change | 0.26 | 0.21 | 0.20 | 0.23 | 0.26 | 0.29 |
| Explanation | 0.14 | 0.12 | 0.07 | 0.21 | 0.16 | 0.13 |
| Omission | 0.02 | 0.01 | 0.02 | 0.04 | 0.14 | 0.08 |
| Modulation | −0.18 | −0.07 | −0.03 | −0.14 | 0.06 | 0.01 |
| Meaning (errors) | 0.36 | 0.35 | 0.35 | 0.33 | −0.15 | −0.07 |

- **Specificity (net effect):** the own axis is the best of the nine for Synonymy and Syntactic change in 3 of 4 models (second in Octen), and for Meaning in all four. For Omission it is also the best, but near zero. For Modulation it is last or next to last.
- **Reading:** net effect rewards making more edits of a kind. With edit quality close to zero, the Synonymy and Syntactic change results may reflect *how much* was done more than *how well*.
- LENS-SALSA was trained on SALSA data, so it is not an independent reference here.

### Training rows and annotators' rankings

In the project's own annotation, people rank several versions of one original on one axis.

| Axis | Training rows (10K) | Ranked cases |
|---|---:|---:|
| Meaning | 20,000 | 0 |
| Fluency | 20,000 | 0 |
| Syntactic change | 14,308 | 1 |
| Synonymy | 10,064 | 2 |
| Compression | 9,690 | 2 |
| Modulation | 9,426 | 2 |
| Omission | 3,916 | 3 |
| Illocution | 2,394 | 3 |
| Explanation | 392 | 2 |

Pairwise agreement is 0.82–0.95 over models and seeds, on 22 comparisons only. These items use the same degradation method as training, so this shows that the degradations were learned.

## 2. Overall quality on SimpEval 2022

360 outputs, 60 originals, one overall human score. Kendall τ.

| Baseline | τ |
|---|---:|
| REFeREE | 0.296 |
| LENS-SALSA | 0.260 |
| Length (inverse ratio) | 0.143 |
| CoLA | 0.124 |
| SARI | 0.109 |
| NLI | 0.039 |

**Synthetic stage** (mean of the 9 axes)

| Model | 5K, mean of 3 seeds | 10K, mean of 3 seeds | 10K, seed 17 | 10K, seed 17, 3 epochs |
|---|---:|---:|---:|---:|
| E5 | 0.141 | 0.148 | 0.193 | 0.166 |
| ezjev | 0.175 | 0.193 | 0.203 | 0.185 |
| Gemma | 0.192 | 0.180 | 0.199 | 0.166 |
| Octen | 0.190 | 0.147 | 0.133 | 0.195 |

- Neither more originals nor three epochs helps consistently. The 3-epoch control has one seed.
- Axis weights fitted on SimpEval-ASSET were below the plain mean in all 8 models tested.

**Human stage** (OVERALL trained on 80 SimpEval-ASSET originals; one seed)

| Model | Synthetic 10K + human | Synthetic 5K + human | Human only |
|---|---:|---:|---:|
| Gemma | 0.346 [0.28, 0.41] | **0.354** [0.29, 0.42] | 0.324 [0.26, 0.39] |
| ezjev | 0.344 [0.28, 0.41] | 0.329 [0.27, 0.39] | 0.289 [0.23, 0.34] |
| Octen | 0.303 [0.23, 0.37] | 0.321 [0.24, 0.39] | 0.239 [0.17, 0.31] |
| E5 | 0.257 [0.19, 0.33] | 0.303 [0.23, 0.37] | 0.176 [0.11, 0.25] |

95% bootstrap intervals by original. E5 uses learning rate 1e-6, better than 1e-7 on ASSET dev in all three settings. Gemma 5K starts from synthetic seed 29; all other synthetic starts use seed 17.

- Gemma 5K also has the best ASSET dev τ (0.728). Its paired difference with LENS-SALSA is [+0.014, +0.177] and with REFeREE [−0.016, +0.124], uncorrected for multiple comparisons.
- Synthetic pretraining gives a higher estimate in all 8 comparisons (+0.02 to +0.13). The gain was not tested for significance.

## 3. Axis separation

Mean Pearson correlation between pairs of axes on SimpEval 2022 outputs.

| Model | Synthetic stage | After human stage |
|---|---:|---:|
| Gemma 5K (seed 29) | 0.71 | 0.97 |
| Gemma 10K | 0.76 | 0.93 |
| ezjev 10K | 0.84 | 0.95 |
| Octen 10K | 0.67 | 0.68 |
| E5 10K | 0.19 | 0.25 |

In Gemma 5K the axes also correlate 0.98 on average with OVERALL. Low correlation elsewhere does not show that the axes are correct. High correlation before the human stage already limits the decoders.

### What the human stage does to Meaning

Same seed and same outputs before → after. For Simplicity-DA, outputs whose original is in SimpEval-ASSET are left out (431 remain).

| Model | SimpEval 2022, 0–100 | SALSA meaning errors | Simplicity-DA |
|---|---:|---:|---:|
| Gemma 5K (seed 29) | 0.28 → 0.15 | 0.31 → 0.09 | 0.53 → 0.66 |
| Gemma 10K | 0.25 → 0.20 | 0.27 → 0.13 | 0.55 → 0.70 |
| ezjev 10K | 0.32 → 0.20 | 0.32 → 0.10 | 0.57 → 0.67 |
| Octen 10K | 0.29 → 0.28 | 0.31 → 0.25 | 0.55 → 0.64 |
| E5 10K | 0.28 → 0.27 | 0.32 → 0.31 | 0.45 → 0.52 |

On SimpEval 2022 and SALSA the Meaning axis of Gemma and ezjev degrades; on the older set it improves. Net strategy scores mostly rise after the human stage, but in the decoders with merged axes this does not indicate a better strategy axis.

## Limits

- One test set for overall quality (60 originals, English), used to compare many variants.
- SALSA judges the edits that were made, not whether a needed strategy was missing, which FEATS should penalise. It covers part of each axis definition.
- SALSA covers the SimpEval 2022 outputs among others, so the two sets are not independent.
- Three-seed means hide variation; net-effect ranges over seeds reach ±0.1 (e.g. ezjev Syntactic change 0.16–0.31).
- Simplicity-DA repeated outputs (4) were merged.
- Simplicity-DA, Human-Likert and SALSA share no original with the synthetic training data (exact match; for SALSA also Jaccard ≥ 0.8).
- Ranked-case counts are those of the export used here. Newer annotations are not included.
- No overlap was found between SimpEval-ASSET and SimpEval 2022 originals (exact, Jaccard ≥ 0.8), nor between SimpEval-ASSET and synthetic training originals.
- Final metadata was lost for the ezjev and Octen 3-epoch runs and the human-only Gemma run (I/O error after saving). Their checkpoints were kept and evaluated.
- Llama-3.1-8B was not run (no access).
