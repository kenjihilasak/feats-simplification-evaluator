# Cabezas

Una **cabeza** es la última capa del scorer: recibe el vector que el modelo saca del texto y lo convierte en un número. Un modelo puede tener una o varias cabezas sobre el mismo cuerpo (*backbone*); cada cabeza aprende una nota distinta.

| Modelo | Cabezas | Cómo sabe qué nota dar |
|---|---|---|
| Variante A: Gemma, ezjev y E5 | 1 | El eje va escrito en el prompt; la misma salida sirve para los 9 ejes y, en 07, para OVERALL |
| Variante B: E5, ezjev y Gemma | 9 en 06, una por eje; 07 añade una 10.ª para OVERALL | Cada eje tiene su propia salida |
| REFeREE | 13: 12 imitan métricas automáticas (etapas 1–2), la 13.ª da la nota humana (etapa 3) | En la etapa 3 solo la cabeza 13 recibe pérdida, pero se actualiza todo el modelo |

**Por qué importa:** con una sola cabeza (A), lo que el modelo aprende de OVERALL en 07 puede arrastrar a los ejes ([[axis-collapse]]).

**Hallazgo:** entre A y B hay poca diferencia en la validación cruzada (E5 y ezjev). Comparación completa en [[08-avance]].

**Se aplica en:** [[06-synthetic-training]] · [[07-human-tuning]]

**Código:** `phase7_feats_training/src/train_pipeline_model.py`, `human_stage_common.py`
