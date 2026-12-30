# 03 · Filtro de calidad
> Se queda con las simplificaciones buenas.

| Entra | Sale |
|---|---|
| Simplificaciones | Simplificaciones buenas, separadas en train / dev |

## Cómo
**Filtro de formato**
- Fuera: vacía, copia del original, varias versiones, notas, truncada, otro idioma.

**Filtro NLI laxo** (mDeBERTa-XNLI, en los dos sentidos)
- Fuera solo las contradicciones claras (≥ 0,5).
- No se exige entailment: Explanation añade información, Omission la quita, Illocution hace preguntas u órdenes, Modulation cambia negaciones.

**Split**
- 10 % de los originales a dev (las dos audiencias juntas).

## Pendiente
- ¿Filtro de complejidad («fuera si la simplificación sigue siendo compleja»)? Hoy no se aplica.

**Código:** `phase6a_positive_generation/src/pilot/` (`postprocess.py`, `score_nli.py`, `to_positives.py`)
