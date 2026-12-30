# FEATS dimensions: proposed structure

Status: **agreed with Serge** (Nov 2026; first proposed 2026-11-05). COMP/SYNT so far only on system-output items.

## Principle

- **Strategies** are operations: what the simplifier does to the text. They are the labels of the strategy classifier.
- **FEATS axes** are quality dimensions: how well the simplification did what the original needed. Each axis is scored 0–1.
- Every strategy is one axis (one-to-one). Two general criteria, which are not operations, complete FEATS.

**FEATS = 7 strategies + 2 general criteria = 9 axes.**

## Strategies

The six E2R strategies (`paper_repos/e2r_tacl_v2/tables/labels.tex`), plus **Illocution**, a strategy E2R lacks:

| # | Strategy | Operation | Source |
|---|---|---|---|
| 1 | Synonymy | A simpler equivalent word or expression replaces the source wording | E2R |
| 2 | Explanation | A concept, reference or relation is made explicit | E2R |
| 3 | Omission | Information unnecessary for the reader is removed | E2R |
| 4 | Compression | Several words or propositions are condensed; their contribution survives | E2R |
| 5 | Syntactic Change | Grammatical form is restructured (category, voice, clause, segmentation; includes former Transposition) | E2R |
| 6 | Modulation | Information is reordered or redistributed (main point first, logical order) | E2R |
| 7 | **Illocution** | The communicative act (informing, instructing, asking) is made direct and explicit for the reader | **to add**; FEATS paper; Carlo calls it "Reformulation" |

## General criteria

Not operations: they apply to every simplification, whatever strategy was used.

| Axis | Question |
|---|---|
| Meaning preservation | Does the text still say what the original says, with nothing lost or altered? |
| Fluency | Is the text grammatical and natural? |

## Organisation by linguistic level

The levels organise the guide and the paper. The axes stay independent for scoring.

| Level | Question | Axes |
|---|---|---|
| Words | Are the words easy? | Synonymy, Explanation |
| Content | Is the amount of information right? | Omission, Compression, Meaning preservation |
| Structure | Are the sentence and the text easy to follow? | Syntactic Change, Modulation |
| Purpose | Is it clear what the text does? | Illocution |
| Correctness | Is it well written? | Fluency |

Syntactic Change is **not** a subgroup of Illocution. The two are at different levels: syntactic change is form (structure), illocution is pragmatics (the purpose of the text). Syntax is often the means of an illocutionary change, but it is not the same thing.

## Scoring rule (each axis)

| Case | Score |
|---|---|
| Needed and applied well | 1 |
| Not needed and not applied | 1 |
| Applied only partially | 0.5 |
| Needed and not applied, or applied harmfully | 0 |

Need depends on the original, not on the classifier. The classifier only detects whether a strategy was applied. Training must include neutral pairs (not needed → 1); see `FEATS_FINETUNING_PIPELINE.md` (step 3) and `../internal_docs/archive/FEATS_AXIS_MODELS_PLAN.md`, "Neutral pairs".

## Relation to other lists

| This proposal | E2R (classifier) | Current FEATS paper | Carlo's definitions |
|---|---|---|---|
| Synonymy | Synonymy | Synonymy | Synonymy |
| Explanation | Explanation | Explanation | Explanation |
| Omission | Omission | Omission | Omission |
| Compression | Compression | not an axis (Meaning + Fluency + Synonymy) | — |
| Syntactic Change | Syntactic Change | not an axis (Modulation + Fluency) | Transposition |
| Modulation | Modulation | Modulation | Modulation |
| Illocution | — | Illocution | Reformulation |
| Meaning preservation | — | Meaning | — |
| Fluency | — | Fluency | — |

## Consequences

- **Classifier:** the six E2R labels are unchanged. Illocution must be added as a seventh label and the classifier retrained or extended. Until then, Illocution pairs are selected by text rules (instruction, question, address to the reader), as in the Phase 6 pipeline.
- **Degradations and scorers:** Compression and Syntactic Change become axes again. They need degradations (first trials: EN items S301–S304; guides already in the review interface) and two new scorers.
- **Paper:** rewrite the paragraph that says Compression and Syntactic Change are not scored, and present Illocution as a strategy added to the E2R typology.
- **Item assignment (e.g. SimpEval):** a strategy is assigned to a pair when at least 2 of the 4 classifiers predict it, so a pair can carry several strategies. The item's axis is the confirmed strategy shared by most versions; on a tie, the human version's. Pairs whose only strategies are Compression or Syntactic Change, or with no consensus, go to Meaning or Fluency until those two axes exist.
