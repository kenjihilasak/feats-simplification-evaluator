# Hiperparámetros

- **Paso** (*t*): una actualización de los pesos tras ver un lote.
- **Lote** (*B*): ejemplos vistos antes de cada paso. La **acumulación** junta lotes pequeños cuando no caben en la GPU (1 × 16 → *B* = 16).
- **Learning rate** (η): cuánto cambian los pesos en cada paso. Alto: rebota. Bajo: lento. No es lo mismo que el paso.
- **Época** (*E*): una pasada por todos los datos. Pasos por época = *N* ÷ *B* (*N* = filas o grupos).
- **Checkpoint:** foto de los pesos en el paso *t*. Se guardan varios y se usa el mejor según el dev.
- **Elegir checkpoint ≠ parar.** Elegir el mejor no pierde datos; parar por paciencia deja datos sin ver.
- **Paciencia** (*p*): cuántas evaluaciones seguidas sin mejorar se aceptan antes de parar. **No se usa** (decidido 10 dic).
- **Saturación:** cuando el dev ya está cerca del techo, las diferencias son ruido.
- **Rango LoRA** (*r*): tamaño de los adaptadores. Más *r* = más capacidad y más memoria.
- **Alfa LoRA** (α): escala de los adaptadores; su efecto es α / *r* (16 y 32 → ×2).
- **Margen del ranking** (*m*): diferencia mínima de puntuación que se exige entre una versión mejor y una peor del mismo grupo.
- **Peso MSE / ranking** (λ): reparte la pérdida: L = L_MSE + λ · L_ranking (hoy λ = 1).
- **Objetivos por nivel** (*y*): la puntuación que debe dar el modelo a cada nivel: limpio 1,0 · leve 0,6 · grave 0,3 · severo 0,0.

Relacionados: [[qlora]] · [[mse-and-ranking]] · [[kendall-tau-and-bootstrap]]

**Se aplica en:** [[06-synthetic-training]] (valores actuales) · [[07-human-tuning]]

**Código:** `phase7_feats_training/`
