# 01 · Pool de originales
> Reúne frases originales (curadas y web) y se queda con las que sirven para simplificar.

| Entra | Sale |
|---|---|
| Corpus curados (Phase 2b) + texto web | Pool v3 por idioma, con la marca fácil / difícil |

## Cómo
**Filtros de forma**
- 20–40 palabras (chino: 50–100 caracteres). Una sola frase por original.
- Entidades nombradas < 20 % y < 5.
- Fuera: basura web, titulares pegados, idioma equivocado, duplicados, comillas o paréntesis sin cerrar.

**Exclusiones**
- Conjunto de evaluación congelado (`evaluation_originals_v3`).

**Marca, no filtro**
- Original ya fácil = clasificador de complejidad «simple» (SMP < 0,1) y, en inglés, FKGL < 10 ([[fkgl-and-easy-originals]]). Alimenta los [[neutral-pairs]].

## Decisiones
- Wikipedia-Vikidia entra solo como originales (su simplificación humana no se usa).
- Probados y descartados: verbo principal, pronombre o conector al inicio, citas, etiqueta de hablante, fragmento subordinado.

## Pendiente
- Ajustar filtros de ZH, AR y RU (siguen en pool v2).

**Código:** `phase6a_positive_generation/src/pool/` (`build_pool.py`, `mark_difficulty.py`)
