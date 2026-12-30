# 01b · Selección del lote
> Elige del pool un lote balanceado que quepa en el tiempo disponible.

| Entra | Sale |
|---|---|
| Pool v3 marcado | Originales del lote |

## Cómo
**Reglas**
- Regla del 15 % (Serge): ninguna fuente ni tema web pasa del 15 %.
- Como mucho 2 frases por documento web.
- Tema web por palabras clave (OpenWebText no trae URL); aproximado.

## Decisiones
- Tamaño: generar + entrenar en menos de 12 h → 100K originales en inglés.

## Pendiente
- Tamaño y reparto para ES, IT, FR, CA.

**Código:** `phase6a_positive_generation/runs/production_en_v1/select.py`
