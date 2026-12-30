# 06 · Entrenamiento sintético
> Enseña al modelo a puntuar los 9 ejes con las filas sintéticas.

| Entra | Sale |
|---|---|
| Filas train / dev | Modelo sintético (9 puntuaciones) |

## Cómo
**Modelos**
- Los mejores de la v1: Gemma 12B y ezjev 4B (QLoRA), y E5 entero.

**Hiperparámetros actuales** (los de la v1; ninguno se ha ajustado aún)

| | Gemma 12B, ezjev (QLoRA) | E5 (entero) |
|---|---|---|
| Learning rate (η) | 1e-4 | 1,5e-5 modelo · 5e-5 cabeza |
| LoRA (*r*, α) | *r* = 16, α = 32 | — |
| Grupos por paso (*B*) | 16 | 32 |
| Épocas (*E*) | 1 | 3 (decidido 9 dic) |
| Selección | época completa, sin paciencia; checkpoint con dev humano reservado (decidido 10 dic) | igual |
| Pérdida | MSE + λ · ranking, λ = 1, *m* = 0,1 | igual |
| Objetivos por nivel (*y*) | 1,0 / 0,6 / 0,3 / 0,0 | igual |
| Salida | eje en el prompt, una cabeza (A); también probado con 9 cabezas (B) | 9 cabezas (B); también probado con una (A) |

**Sin probar:** η, *r*, *m*, λ, *y* (ver [[hyperparameters]]).

**Cómo lo hacen los otros scorers (etapa sin notas humanas)**

| Scorer | Forma | Datos | Qué aprende | Épocas | η | Elección |
|---|---|---|---|---|---|---|
| FEATS | Etapa propia (06) | 866.151 filas: degradaciones de simplificaciones buenas en 6 idiomas | Ordenar niveles por eje (9 ejes) | 1 (Gemma, ezjev), 3 (E5) | 1e-4 (QLoRA), 1,5e-5 / 5e-5 (E5) | Época completa, sin paciencia |
| REFeREE | 2 etapas propias | Etapa 1: ~200K oraciones de OpenWebText simplificadas por MUSS y GPT-3, 40 % degradadas. Etapa 2: ~1.536 pares con referencia humana (Newsela, WikiSmall, WikiLarge) | Imitar métricas automáticas: SBERT, GPT-2, FKGL (etapa 1) + BLEU, SARI, BERTScore (etapa 2) | Hasta 3 y hasta 30 | 1e-5 y 1e-5 | Parada temprana con la pérdida en dev |
| SIMPLE | Sin etapa propia: se mezcla con las notas humanas (ver [[07-human-tuning]]) | 507.940 tripletas de preferencia (Newsela, OneStopEnglish, ASSET; una parte sale de las notas de SimpEval PAST) + 29.573 adversariales | Preferir la versión más simple; puntuar bajo copias, desorden y borrados | ver 07 | ver 07 | ver 07 |

LENS y LENS-SALSA no tienen etapa sin notas humanas (ver [[07-human-tuning]]).

Fuentes: REFeREE, detalles de entrenamiento (`p.txt` l. 885–893) y notas `paper_repos/referee/REFEREE_NOTES.md`; SIMPLE §4.2.

**Cómo se mide durante el entrenamiento**
- **Dev sintético:** hasta 600 filas por eje (~1.930 grupos). Cada grupo es una simplificación limpia y sus degradaciones (leve, grave, severa).
- **Kendall τ por grupo:** compara el orden del modelo con el orden correcto, par por par; se promedia sobre los grupos. 1 = orden perfecto, 0 = azar; 0,95 ≈ 97,5 % de los pares bien ordenados.
- **Sin parada por paciencia** (decidido 10 dic): se entrena la época completa, se guardan checkpoints cada N pasos y se elige el mejor con un dev humano reservado que no se use en 08. El dev sintético queda como comprobación.

**Por qué el dev sintético se satura**
- Las degradaciones se diseñaron para que el orden sea claro: con unos miles de grupos el modelo ya lo aprende y τ queda en ~0,95.
- Desde ahí, las diferencias (p. ej. 0,953 frente a 0,951) son del tamaño del ruido de ~1.900 grupos, así que la parada salta pronto.
- Los errores que quedan están en los ejes con menos datos (Explanation, Illocution).
- Un τ sintético alto solo dice que el modelo distingue degradaciones artificiales; el acuerdo con jueces humanos se mide en 08.

**Por qué sin paciencia**
- El primer entrenamiento (9 dic) con paciencia 2 se paró tras ver el 2–8 % de los datos.
- Ninguna de las métricas con las que nos comparamos (REFeREE, LENS, LENS-SALSA, SIMPLE) usa paciencia: entrenan épocas fijas y eligen el mejor checkpoint, con humanos cuando los hay.

## Decisiones
- 1 época (Gemma, ezjev): en la v1 la parada temprana cortó dentro de la primera época y 3 épocas no mejoraron. E5: 3 épocas, porque es rápido.
- Primer modelo (9 dic): EN, ES, IT, FR, CA y RU; solo simplificaciones B1; tope de 30.000 filas de entrenamiento por idioma × eje (866.293 filas).

**Código:** `phase7_feats_training/configs/models/`
