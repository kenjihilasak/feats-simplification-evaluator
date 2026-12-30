# QLoRA

Congela el modelo grande en 4 bits y entrena adaptadores pequeños (LoRA, rango *r*, escala α). Como se entrena poco, usa η más alto (1e-4) que un modelo entero (1e-5). E5 no lo usa: se entrena entero.

**Se aplica en:** [[06-synthetic-training]] · [[07-human-tuning]]

**Código:** `phase7_feats_training/`
