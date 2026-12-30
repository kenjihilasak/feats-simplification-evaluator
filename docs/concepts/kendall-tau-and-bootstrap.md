# Kendall tau y bootstrap

τ mide si dos listas ordenan igual: 1 igual, 0 sin relación, negativo al revés. **Por grupo:** se calcula dentro de cada original y se promedia (τ = 0,95 ≈ 97,5 % de pares bien). El bootstrap por original da el margen de error; si el intervalo de una diferencia incluye 0, no se puede afirmar que haya diferencia.

**Se aplica en:** [[06-synthetic-training]] (dev sintético) · [[08-evaluation]]

**Código:** `phase7_feats_training/`

**Hallazgo:** [[results-explained]] · [[reports]]
