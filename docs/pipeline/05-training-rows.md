# 05 · Filas de entrenamiento
> Convierte los grupos en filas (original, candidato, eje, objetivo).

| Entra | Sale |
|---|---|
| Grupos por eje + originales fáciles | `train.jsonl`, `dev.jsonl` |

## Cómo
**Reglas**
- [[one-row-teaches-one-axis]].
- Añade [[neutral-pairs]] con los originales fáciles.
- Respeta el split de la etapa 03.
- Se detiene si hay fuga hacia evaluación ([[leakage-control]]).

## Pendiente
- ¿Entran las simplificaciones humanas (WikiAuto, Vikidia) junto a las de Gemma? Hoy no.

**Código:** `phase7_feats_training/`
