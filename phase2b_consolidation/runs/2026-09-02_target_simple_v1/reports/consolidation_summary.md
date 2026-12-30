# Phase 2b consolidation summary

Input: `phase2a_cleaning/runs/2026-09-02_complexity_target_simple_smp01_labse062_095_full_flat_v3/cleaned`.

| Language | Cleaned observations | Unique pairs | Exact duplicates removed | Partially retained pairs |
|---|---:|---:|---:|---:|
| **All** | **134,367** | **133,800** | **567** | **58** |
| ca | 232 | 232 | 0 | 0 |
| de | 124 | 107 | 17 | 2 |
| en | 73,701 | 73,586 | 115 | 9 |
| es | 1,930 | 1,930 | 0 | 0 |
| fr | 31,259 | 31,042 | 217 | 6 |
| it | 4,236 | 4,236 | 0 | 1 |
| ja | 3,846 | 3,812 | 34 | 7 |
| pt-BR | 123 | 85 | 38 | 10 |
| ru | 18,900 | 18,754 | 146 | 23 |
| sl | 14 | 14 | 0 | 0 |
| ur | 2 | 2 | 0 | 0 |

Each output row is one canonical original–simplification pair. Different simplifications
of the same original remain separate and share `canonical_original_id`. A partially retained
pair survived Phase 2a in at least one, but not all, of its Phase 1 source occurrences.
