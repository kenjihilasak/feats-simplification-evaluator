# 05 · Filas de entrenamiento — Avance
*Actualizado: 9 dic 2026*

Script: `phase7_feats_training/src/build_production_dataset.py` · config `configs/experiments/production_v1_rows.json`.

| Idioma | Estado |
|---|---|
| EN, ES, IT, FR, CA, RU (solo B1) | hecho: 2.155.529 filas de entrenamiento y 243.805 de dev (`rows_6lang_b1`); con tope 30.000 por idioma × eje: 866.293 (`rows_6lang_b1_cap30k`) |
| AR | espera a 04 (corriendo) |
| ZH | espera a 04 (portando) |
| Humanas (WikiAuto, ASSET) | faltan sus degradaciones de producción |

**Qué hace el script**
- Una combinación simplificación × eje viene de un solo trabajo (graduadas > reglas > comp_synt): sin repetidos.
- Quita candidatos repetidos dentro de un grupo y grupos con un solo nivel.
- Fuera de EN quita degradaciones con artículos ingleses que no están en la simplificación («d'est an oest»).
- Marca fácil/difícil: de la simplificación o, si falta, del pool v3.
- Pares neutrales (original fácil o casi copia): como mucho 10 % por idioma × eje.
- Saca los originales que coinciden con evaluación (exacto o Jaccard ≥ 0,8; bigramas de caracteres en ZH).
- Tope de filas por idioma × eje: opcional (hoy sin tope).

**Decidido (9 dic):** entran las humanas de WikiAuto y ASSET (como en la v1 10K); la parte simplificada de Vikidia no. Comparación: modelo con 5 idiomas frente a modelo con 8.

**Causa del «an»:** `detokenize` aplica las reglas de artículos del inglés cuando no se le pasa el idioma. Corregido solo para ZH; al rehacer otros idiomas, corregir para todos.
