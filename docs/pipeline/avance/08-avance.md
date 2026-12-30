# 08 · Evaluación general — Avance
*Actualizado: 27 dic 2026*

**SimpEval 2022 (EN), Kendall τ con la nota humana [IC 95 %]**

Las filas del [Experimento B](07-avance.md) corresponden a checkpoints de una cabeza ajustados con los tres conjuntos humanos. El Δ de cada fila compara su τ de OVERALL con el del ajuste anterior del mismo modelo y checkpoint sintético.

| Modelo | Sin ajuste (06, media de los 9 ejes) | Con ajuste (07) |
|---|---:|---:|
| E5 cortado por paciencia (9 dic) | 0,218 [0,16; 0,28] | — |
| E5 época 1 | 0,200 [0,13; 0,28] | 0,257 [0,19; 0,32] |
| E5 época 2 | **0,260** [0,19; 0,34] | 0,267 [0,20; 0,33] |
| E5 época 3 | 0,192 [0,12; 0,26] | 0,231 [0,17; 0,29] |
| ezjev cortado por paciencia (9 dic) | 0,205 [0,13; 0,27] | — |
| ezjev época 1 | 0,246 [0,18; 0,31] | **0,310** [0,25; 0,37] |
| E5 · Experimento B (9 cabezas) | — | 0,296 [0,23; 0,36] (15 épocas, Δ +0,029 frente a su ajuste anterior) |
| ezjev · Experimento B, variante A | — | 0,314 [0,26; 0,38] (15 épocas, Δ +0,004 frente a su ajuste anterior) |
| ezjev · Experimento B, variante B (9 cabezas) | — | 0,274 [0,21; 0,34] (ajuste final con todo; job Calder 1189803) |
| Gemma cortado por paciencia (9 dic) | 0,248 [0,18; 0,32] | — |
| Gemma época 1 | 0,238 [0,18; 0,30] | 0,299 [0,23; 0,37] |
| REFeREE | 0,296 [0,23; 0,36] | |
| LENS-SALSA | 0,260 [0,18; 0,34] | |
| SIMPLE (large) | 0,314 [0,25; 0,38] | |

- η del ajuste: E5 1e-6, ezjev y Gemma 2e-5.
- Gemma ajustado (0,299) queda entre REFeREE y ezjev; los tres intervalos se solapan.
- **ezjev época 1 ajustado (0,310) es el mejor modelo hasta ahora**: supera a REFeREE (0,296) y LENS-SALSA (0,260), aunque los intervalos se solapan.
- Los intervalos se solapan: ninguna diferencia entre épocas es clara.
- El ajuste con humanos sube más a las épocas 1 y 3 que a la 2.
- E5 época 2 empata con LENS-SALSA y queda por debajo de REFeREE (también dentro del intervalo).
- **Rankings de los anotadores (export viejo):** solo 1–3 casos por eje; reemplazado por la evaluación del 7 dic (abajo).
- **SIMPLE (large)**: 0,314, el más alto, empatado con ezjev ajustado (0,310). Ojo: el paper de SIMPLE elige su checkpoint con SimpEval 2022, que es también su test, así que su número es optimista. El archivo `simpeval_2022_simple.jsonl` que faltaba no era SIMPLE sino baselines de longitud; las predicciones reales están en `phase5_external_metrics/runs/simple_simpeval_2022_v1/`.


**SimpEval 2022 por grupo** (modelos con ajuste humano, τ de Kendall con la nota humana; grupos pequeños, sin IC):

**Por tipo de oración:**

| Tipo de oración | n | ezjev | Gemma | E5 | SIMPLE | REFeREE | LENS-SALSA |
|---|---:|---:|---:|---:|---:|---:|---:|
| Splittings | 227 | 0,24 | 0,23 | 0,22 | 0,24 | 0,22 | 0,24 |
| Paraphrases | 96 | 0,47 | 0,49 | 0,34 | 0,36 | 0,53 | 0,32 |
| Deletions | 37 | 0,23 | 0,17 | 0,06 | 0,30 | 0,03 | 0,05 |

**Por sistema:**

| Sistema | n | ezjev | Gemma | E5 | SIMPLE | REFeREE | LENS-SALSA |
|---|---:|---:|---:|---:|---:|---:|---:|
| GPT-3-few-shot | 60 | 0,07 | 0,25 | 0,15 | 0,05 | 0,23 | 0,17 |
| GPT-3-zero-shot | 60 | 0,06 | 0,23 | 0,13 | 0,17 | 0,23 | 0,16 |
| Human 1 Writing | 60 | 0,14 | 0,06 | 0,06 | 0,18 | −0,07 | 0,12 |
| Human 2 Writing | 60 | 0,18 | 0,12 | 0,09 | 0,27 | 0,10 | 0,20 |
| Muss | 60 | 0,41 | 0,37 | 0,33 | 0,39 | 0,36 | 0,26 |
| T5-3B | 60 | 0,37 | 0,30 | 0,14 | 0,29 | 0,43 | 0,21 |

- Deletions y textos escritos por humanos son los puntos débiles de FEATS; SIMPLE es mejor ahí.
- Con salidas de GPT-3, Gemma (0,23–0,25) supera a ezjev (0,06–0,07).

---

**Rankings de los anotadores (export 7 dic; E5 y ezjev en Calder, Gemma en Aire).** Modelos de 06, sin ajuste humano. 665 casos válidos (694 enviados menos empates "SameBad"/"Same"). Medida: acuerdo por pares (0,50 = azar), todos los idiomas juntos.

| Eje | Casos | Pares | E5 corte | E5 ép. 1 | E5 ép. 2 | E5 ép. 3 | ezjev corte | ezjev ép. 1 | Gemma corte | Gemma ép. 1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fluency | 114 | 327 | 0,96 | 0,96 | 0,93 | 0,92 | 0,95 | 0,95 | 0,94 | 0,95 |
| Meaning | 122 | 297 | 0,90 | 0,91 | 0,91 | 0,91 | 0,94 | 0,94 | 0,92 | 0,94 |
| Omission | 109 | 150 | 0,86 | 0,89 | 0,89 | 0,89 | 0,74 | 0,79 | 0,73 | 0,83 |
| Synonymy | 95 | 134 | 0,81 | 0,79 | 0,78 | 0,77 | 0,77 | 0,81 | 0,79 | 0,85 |
| Modality | 58 | 126 | 0,76 | 0,80 | 0,77 | 0,75 | 0,75 | 0,79 | 0,75 | 0,74 |
| Illocution | 53 | 41 | 0,73 | 0,68 | 0,63 | 0,68 | 0,66 | 0,61 | 0,88 | 0,71 |
| Compression | 53 | 109 | 0,65 | 0,61 | 0,65 | 0,70 | 0,58 | 0,63 | 0,61 | 0,63 |
| Syntactic Change | 21 | 45 | 0,56 | 0,49 | 0,42 | 0,49 | 0,53 | 0,51 | 0,58 | 0,40 |
| Explanation | 40 | 61 | 0,34 | 0,30 | 0,43 | 0,43 | 0,25 | 0,28 | 0,25 | 0,38 |
| **Media de los 9 ejes** | | | **0,73** | 0,72 | 0,71 | 0,73 | 0,69 | 0,70 | 0,72 | 0,71 |
| Todos los pares | 665 | 1.290 | 0,82 | 0,82 | 0,81 | 0,82 | 0,80 | 0,81 | 0,80 | 0,82 |

**Por idioma (todos los ejes juntos):**

| Idioma | Casos | Ejes con casos | E5 ép. 2 | E5 ép. 3 | ezjev ép. 1 | Gemma ép. 1 |
|---|---:|---|---:|---:|---:|---:|
| IT | 408 | los 9 | 0,77 | 0,77 | 0,77 | 0,76 |
| ES | 87 | COMP, FLUENCY, MEANING, OMIT | 0,89 | 0,89 | 0,92 | 0,93 |
| CA | 78 | COMP, FLUENCY, MEANING, OMIT | 0,90 | 0,87 | 0,86 | 0,88 |
| EN | 92 | 8 (SYNT: 1 caso) | 0,82 | 0,82 | 0,82 | 0,85 |

- **Bien (≥0,75):** Fluency, Meaning, Omission, Synonymy, Modality.
- **Débil:** Illocution y Compression (0,6–0,7).
- **Al azar:** Syntactic Change (~0,5).
- **Invertido:** Explanation (0,25–0,43): el modelo prefiere la versión que los anotadores ponen peor. Revisar qué premia la cabeza EXPL frente a lo que piden los anotadores.
- Gemma época 1: mejor en Synonymy (0,85) y por idioma (EN 0,85, ES 0,93), pero Syntactic Change cae a 0,40.
- Ningún modelo gana claramente: las diferencias entre E5 y ezjev son pequeñas y dependen del eje (ezjev mejor en Meaning, E5 en Omission).
- Sin intervalos todavía; con 21–122 casos por eje, diferencias de <0,05 no son fiables.
- Datos: `phase7_feats_training/runs/production_v1/s1v3_calder/summary.json`.


---

**Rankings de los anotadores (export 14 dic) — FEATS frente a SIMPLE, REFeREE y LENS-SALSA.** Modelos de 07 (con ajuste humano). 704 ítems. Medida: τ = 2 × acuerdo por pares − 1 (0 = azar), IC 95 % por bootstrap de casos. Todos usan una sola nota global (OVERALL en FEATS).

| Métrica | Todos [IC 95 %] | Fluency | Meaning | Omission | Synonymy | Modality | Illocution | Compression | Syntactic Ch. | Explanation |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma | **0,61** [0,55; 0,66] | 0,90 | 0,86 | 0,49 | 0,52 | 0,56 | 0,63 | 0,14 | 0,09 | −0,49 |
| ezjev | 0,53 [0,47; 0,58] | 0,88 | 0,80 | 0,25 | 0,41 | 0,56 | 0,37 | −0,03 | 0,20 | −0,49 |
| E5 | 0,49 [0,44; 0,54] | 0,69 | 0,56 | 0,66 | 0,31 | 0,51 | 0,49 | 0,37 | 0,02 | −0,38 |
| SIMPLE | 0,42 [0,36; 0,47] | 0,54 | 0,50 | 0,79 | 0,57 | 0,27 | 0,37 | 0,16 | −0,16 | −0,68 |
| REFeREE | 0,28 [0,23; 0,34] | 0,57 | 0,26 | 0,26 | 0,03 | 0,52 | 0,12 | 0,14 | −0,24 | −0,24 |
| LENS-SALSA | 0,26 [0,20; 0,32] | 0,54 | 0,11 | 0,37 | 0,12 | 0,37 | 0,27 | −0,05 | 0,16 | −0,21 |

- Los 3 modelos FEATS superan a SIMPLE, REFeREE y LENS-SALSA.
- Con la nota del eje del ítem en vez de OVERALL: Gemma 0,66 [0,61; 0,71], E5 0,65 [0,60; 0,70], ezjev 0,63 [0,58; 0,68].
- Explanation sale invertido para todas las métricas, también las externas: revisar esos ítems a mano.
- Este τ no se compara con el de SimpEval 2022: estos pares son más fáciles.
- Datos: `phase7_feats_training/runs/s1_compare_2026-12-14/report.json`.

**Modelos finales del Experimento B en los rankings de los anotadores (704 ítems, 23 dic).** Calder, jobs 1324110–11 y 1324159.

| Modelo | τ OVERALL | τ eje |
|---|---:|---:|
| Gemma 12B, 3 conjuntos con CV | 0,543 [0,49; 0,60] | 0,677 [0,63; 0,72] |
| ezjev B (9 cabezas), 3 conjuntos con CV | 0,561 [0,51; 0,62] | 0,652 [0,60; 0,70] |
| ezjev A (1 cabeza), 3 conjuntos con CV | 0,528 [0,47; 0,59] | 0,628 [0,57; 0,68] |
| Gemma, solo SimpEval-ASSET (14 dic) | 0,606 | 0,661 |

- Con los 3 conjuntos, el OVERALL de Gemma baja de 0,61 a 0,54 en los rankings de los anotadores, aunque sube en SimpEval 2022 (0,299 → 0,315). La nota por eje sube un poco (0,661 → 0,677).
- Todos siguen por encima de SIMPLE (0,42), REFeREE (0,29) y LENS-SALSA (0,26).

**1 cabeza (A) frente a 9 cabezas + 10.ª de OVERALL (B)** (26 dic; todos ajustados con los 3 conjuntos; A y B parten del mismo tipo de checkpoint de 06)

| Modelo | Medida | A | B |
|---|---|---:|---:|
| ezjev | CV, τ ASSET | 0,655 | 0,654 |
| ezjev | SimpEval 2022 | **0,314** [0,26; 0,38] | 0,248 [0,19; 0,32] |
| ezjev | Anotadores, OVERALL | 0,528 [0,47; 0,59] | 0,536 [0,48; 0,59] |
| E5 | CV, τ ASSET | 0,586 | 0,584 |
| E5 | SimpEval 2022 | 0,306 [0,24; 0,37] | 0,296 [0,23; 0,36] |
| E5 | Anotadores, OVERALL | 0,539 [0,49; 0,59] | falta |
| Gemma | CV, τ ASSET | 0,686 | 0,685 |
| Gemma | SimpEval 2022 | 0,315 [0,25; 0,38] | 0,324 [0,26; 0,39] |
| Gemma | Anotadores, OVERALL | 0,543 [0,49; 0,60] | 0,545 [0,49; 0,60] |

- Diferencia B − A en SimpEval 2022 (bootstrap pareado por original, IC 95 %): Gemma +0,008 [−0,05; +0,06], E5 −0,010 [−0,06; +0,04], ezjev −0,066 [−0,13; −0,01].
- Diferencia B − A con los anotadores (OVERALL): Gemma +0,002 [−0,04; +0,05], ezjev +0,008 [−0,04; +0,05].
- Empatan, salvo ezjev en SimpEval 2022, donde gana 1 cabeza. **Decidido (26 dic): 1 cabeza.**
- Desde el checkpoint de 06 con mejor dev: ezjev B 0,274 en SimpEval 2022 y 0,561 con los anotadores; E5 A 0,281 [0,22; 0,34] y 0,516 [0,46; 0,57].

---

**Ajuste con la mitad de los rankings de los anotadores** (27 dic; 1 cabeza; test = los otros 430 ítems del export del 26 dic)

| Modelo | Medida | Actual (3 conjuntos) | Solo eje | Eje + OVERALL |
|---|---|---:|---:|---:|
| Gemma | Anotadores, eje | 0,700 | **0,737** | 0,707 |
| Gemma | Anotadores, OVERALL | 0,573 | 0,616 | **0,633** |
| Gemma | SimpEval 2022 | **0,315** | 0,314 | 0,292 |
| ezjev | Anotadores, eje | 0,677 | 0,699 | **0,707** |
| ezjev | Anotadores, OVERALL | 0,590 | 0,598 | **0,631** |
| ezjev | SimpEval 2022 | 0,314 | 0,325 | **0,331** |
| E5 | Anotadores, eje | 0,642 | **0,693** | 0,685 |
| E5 | Anotadores, OVERALL | 0,606 | 0,610 | **0,639** |
| E5 | SimpEval 2022 | **0,306** | 0,299 | 0,282 |

Diferencias pareadas (bootstrap, IC 95 %):

- **Solo eje − actual, nota del eje:** Gemma +0,037 [+0,01; +0,06], ezjev +0,022 [−0,01; +0,05], E5 +0,051 [+0,02; +0,09]; media +0,037 [+0,02; +0,06]. Sin Explanation, media +0,021 [+0,004; +0,04].
- **Solo eje − actual, SimpEval 2022:** Gemma −0,002, ezjev +0,011, E5 −0,007; los tres intervalos incluyen el 0.
- **Eje + OVERALL − solo eje, SimpEval 2022:** Gemma −0,022 [−0,04; −0,01], ezjev +0,006 [−0,02; +0,03], E5 −0,017 [−0,04; +0,01].
- **Eje + OVERALL − solo eje, OVERALL con los anotadores:** media +0,026 [+0,01; +0,05]. Es lo que esa variante entrena, y los anotadores ordenaron por eje.
- **Explanation** (24 casos, nota del eje): E5 −0,42 → 0,47; ezjev −0,11 → 0,16; Gemma 0,00 → 0,11 (solo eje).
- Estas cifras no se comparan con las de 704 ítems de arriba: cambian los ítems.
