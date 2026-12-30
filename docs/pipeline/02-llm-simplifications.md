# 02 · Simplificaciones LLM
> Un LLM simplifica cada original para dos audiencias.

| Entra | Sale |
|---|---|
| Originales del lote | 2 simplificaciones por original |

## Cómo
**Modelo**
- Gemma 4 31B (`google/gemma-4-31B-it`), local con vLLM, 2 GPU L40S.
- Prompt `strict`, temperatura 0.

**Audiencias**
- B1 y CI < 70.

## Decisiones
- Gemma 4 31B elegido en el [[02a-generator-pilot]] (DeepSeek era mejor pero de pago).
- Niños descartado: sale casi igual que B1.

**Código:** `phase6a_positive_generation/src/pilot/generate_local.py`
