# 07 · Ajuste con humanos — Avance
*Actualizado: 27 dic 2026*

**E5 (6 idiomas, B1, tope 30.000), época completa.** Cada checkpoint de fin de época sintética se ajusta con SimpEval-ASSET (1.920 filas): 20 épocas de ajuste fijas, sin paciencia, mejor época según el dev de SimpEval-ASSET (480).

| Checkpoint de origen (época sintética, 06) | η del ajuste | τ dev SimpEval-ASSET | τ SimpEval 2022 (overall) [IC 95 %] |
|---|---|---:|---:|
| Época 1 | 1e-6 | 0,601 | 0,257 [0,19; 0,32] |
| Época 1 | 1e-7 | 0,463 | 0,142 [0,07; 0,21] |
| Época 2 | 1e-6 | 0,567 | **0,267** [0,20; 0,33] |
| Época 2 | 1e-7 | 0,435 | 0,209 [0,13; 0,28] |
| Época 3 | 1e-6 | 0,523 | 0,231 [0,17; 0,29] |
| Época 3 | 1e-7 | 0,382 | 0,165 [0,09; 0,24] |

- η = 1e-6 gana siempre a 1e-7.
- El mejor dev (época 1) no es el mejor en SimpEval 2022 (época 2): el dev de 480 filas no predice bien.

**ezjev (6 idiomas, B1, tope 30.000).** Origen: su única época sintética (06). Ajuste: 20 épocas sobre SimpEval-ASSET, η = 2e-5 (el de la v1).

| Checkpoint de origen (época sintética, 06) | η del ajuste | τ dev SimpEval-ASSET | τ SimpEval 2022 (overall) [IC 95 %] |
|---|---|---:|---:|
| Época 1 | 2e-5 | 0,653 | **0,310** [0,25; 0,37] |

**Gemma (6 idiomas, B1, tope 30.000).** Origen: su única época sintética (06). Ajuste: 20 épocas sobre SimpEval-ASSET, η = 2e-5.

| Checkpoint de origen (época sintética, 06) | η del ajuste | τ dev SimpEval-ASSET | τ SimpEval 2022 (overall) [IC 95 %] |
|---|---|---:|---:|
| Época 1 | 2e-5 | 0,700 | 0,299 [0,23; 0,37] |

- Gemma tiene el mejor dev (0,700), pero en SimpEval 2022 queda por debajo de ezjev (0,310): otra vez el dev no predice el test.


**Evolución durante las 20 épocas de ajuste** (τ dev SimpEval-ASSET / pérdida de entrenamiento):

| Época de ajuste | E5 (ép. 2, η 1e-6) | ezjev (η 2e-5) | Gemma (η 2e-5) |
|---:|---|---|---|
| 1 | 0,393 / 0,741 | 0,513 / 1,457 | 0,607 / 0,600 |
| 2 | 0,434 / 0,524 | 0,588 / 0,284 | 0,649 / 0,202 |
| 3 | 0,454 / 0,457 | 0,615 / 0,179 | 0,653 / 0,161 |
| 4 | 0,471 / 0,414 | 0,613 / 0,106 | 0,661 / 0,104 |
| 5 | 0,483 / 0,372 | 0,621 / 0,089 | 0,679 / 0,067 |
| 6 | 0,496 / 0,346 | 0,623 / 0,063 | 0,669 / 0,062 |
| 7 | 0,510 / 0,307 | 0,622 / 0,058 | 0,678 / 0,044 |
| 8 | 0,514 / 0,284 | 0,630 / 0,041 | 0,683 / 0,041 |
| 9 | 0,524 / 0,260 | 0,631 / 0,054 | 0,685 / 0,037 |
| 10 | 0,529 / 0,251 | 0,634 / 0,034 | 0,681 / 0,032 |
| 11 | 0,535 / 0,237 | 0,636 / 0,035 | 0,688 / 0,032 |
| 12 | 0,542 / 0,221 | 0,636 / 0,032 | 0,692 / 0,023 |
| 13 | 0,548 / 0,201 | 0,639 / 0,027 | 0,690 / 0,022 |
| 14 | 0,553 / 0,190 | 0,644 / 0,023 | 0,686 / 0,028 |
| 15 | 0,557 / 0,182 | 0,641 / 0,024 | 0,691 / 0,020 |
| 16 | 0,558 / 0,177 | 0,646 / 0,021 | 0,693 / 0,020 |
| 17 | 0,561 / 0,166 | 0,649 / 0,021 | 0,694 / 0,019 |
| 18 | 0,561 / 0,153 | 0,646 / 0,023 | 0,700 / 0,020 |
| 19 | 0,566 / 0,148 | 0,648 / 0,025 | 0,698 / 0,019 |
| 20 | 0,567 / 0,142 | 0,653 / 0,017 | 0,694 / 0,018 |

- El dev sube poco después de la época ~8 (Gemma 0,683 → 0,700), mientras la pérdida casi llega a 0: el modelo ya casi memoriza las 1.920 filas.
- El mejor dev no garantiza el mejor SimpEval 2022 (Gemma: mejor dev, pero 0,299 < ezjev 0,310).


---

## Experimento B · Validación cruzada del ajuste humano

La variante A usa una cabeza y recibe el eje en el prompt. El ajuste usa SimpEval-ASSET, Simplicity-DA y Human-Likert, en seis particiones 4-1-1 por original. SimpEval-ASSET aporta la nota global. Simplicity-DA y Human-Likert aportan las notas de Meaning, Fluency y simplicity.

Las opciones de la tabla indican cómo se usa la nota humana de simplicity. En **opción 1**, se reserva para medir la correlación con la media de las siete estrategias (peso 0). En **opción 3**, también se usa para enseñar al modelo a ordenar pares de simplificaciones según esa media (peso 0,3). En ambas opciones se usan los tres datasets para ajustar el modelo.

Las tablas de 8 y 15 épocas muestran la media de los tests de las seis particiones internas. La pregunta de si ezjev variante A mejora sobre el ajuste anterior y supera a SIMPLE o REFeREE se responde con el τ de OVERALL en **SimpEval 2022**. El ajuste definitivo de esta variante con todos los datos y su evaluación externa están pendientes. La comparación se publicará en la tabla de [SimpEval 2022 de la etapa 08](08-avance.md), junto con los resultados de referencia.

**E5** (origen: época 2 sintética; Aire, terminado 15 dic):

| Simplicity | η | τ ASSET | DA Meaning | DA Fluency | DA simplicity (media estrategias) | Likert Meaning | Likert Fluency | Likert simplicity (media estrategias) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Opción 3 (0,3) | 1e-6 | **0,550** | **0,756** | **0,778** | **0,581** | **0,734** | **0,708** | **0,590** |
| Opción 3 (0,3) | 5e-7 | 0,501 | 0,719 | 0,752 | 0,505 | 0,689 | 0,656 | 0,540 |
| Opción 1 (0) | 1e-6 | 0,535 | 0,736 | 0,767 | 0,504 | 0,715 | 0,687 | 0,543 |
| Opción 1 (0) | 5e-7 | 0,487 | 0,694 | 0,733 | 0,439 | 0,649 | 0,633 | 0,502 |

τ = Kendall; las demás columnas son Pearson.

- La opción 3 gana a la opción 1 en todas las medidas, sobre todo en simplicity (DA 0,504 → 0,581).
- η 1e-6 gana a 5e-7.
- Con el tope de 8 épocas, el dev elige la época 8 en las seis particiones.
- Datos: `phase7_feats_training/runs/human_cv_v1/runs/e5/`.

**ezjev** (origen: época 1 sintética; Calder, terminado 15 dic):

| Simplicity | η | τ ASSET | DA Meaning | DA Fluency | DA simplicity (media estrategias) | Likert Meaning | Likert Fluency | Likert simplicity (media estrategias) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Opción 3 (0,3) | 1e-5 | **0,644** | **0,856** | **0,788** | **0,745** | **0,848** | **0,705** | **0,680** |
| Opción 3 (0,3) | 5e-6 | 0,619 | 0,837 | 0,772 | 0,717 | 0,820 | 0,670 | 0,649 |
| Opción 1 (0) | 1e-5 | 0,640 | 0,850 | 0,784 | 0,725 | 0,844 | 0,697 | 0,666 |
| Opción 1 (0) | 5e-6 | 0,614 | 0,826 | 0,764 | 0,693 | 0,802 | 0,651 | 0,628 |

- A 8 épocas, ezjev supera a E5 en seis de las siete medidas de la tabla (τ ASSET 0,644 frente a 0,550). En Likert Fluency, E5 obtiene 0,708 y ezjev 0,705.
- Igual que en E5: gana la opción 3 y el η mayor, aunque con ezjev la ventaja de la opción 3 es pequeña.
- La mejor época es casi siempre la 8: probar más épocas también aquí.
- Datos: `phase7_feats_training/runs/human_cv_v1/runs/ezjev/`.

**ezjev variante B (9 cabezas + OVERALL, 06; Calder, job 1142873).** Terminó el entrenamiento y guardó el checkpoint, pero el job falló al final al escribir el resumen (no encuentra git en Calder). Checkpoint: `/scratch-calder/users/pjbd103/feats-ezjev-b/results/ezjev_b-full-1142873/checkpoint`. El ajuste humano de este checkpoint está en la extensión descrita abajo.

**Experimento B · Extensión a 15 épocas.** Opción 3 (peso 0,3). Media aritmética de las seis particiones de test. La época se selecciona en dev por la media de τ ASSET y los cuatro Pearson de Meaning y Fluency en DA y Likert.

| Modelo | η | τ ASSET | DA Meaning | DA Fluency | DA simplicity (media estrategias) | Likert Meaning | Likert Fluency | Likert simplicity (media estrategias) | Mejores épocas (particiones 0–5) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| E5 B (9 cabezas) | 1e-6 | 0,584 | 0,787 | 0,787 | 0,638 | 0,758 | 0,733 | 0,629 | 14, 15, 15, 15, 14, 14 |
| E5 A (1 cabeza) | 1e-6 | 0,580 | 0,790 | 0,784 | 0,673 | 0,767 | 0,728 | 0,668 | 14, 15, 15, 15, 15, 15 |
| ezjev A | 1e-5 | **0,655** | **0,863** | 0,789 | **0,762** | **0,855** | 0,709 | **0,686** | 14, 13, 15, 13, 15, 15 |
| ezjev B (9 cabezas) | 1e-5 | 0,652 | 0,859 | 0,810 | 0,711 | 0,832 | 0,719 | 0,658 | 14, 13, 15, 15, 15, 6 |
| Gemma 12B | 1e-5 | **0,686** | **0,876** | 0,803 | **0,784** | **0,868** | **0,779** | **0,696** | 15, 11, 10, 13, 15, 13 |
| Gemma B (9 cabezas) | 1e-5 | 0,685 | 0,860 | 0,817 | 0,744 | 0,866 | 0,777 | 0,733 | 14, 15, 14, 13, 13, 15 |
| E5 A, desde el final de la época 2 | 1e-6 | 0,586 | 0,795 | 0,796 | 0,673 | 0,768 | 0,740 | 0,684 | 15, 15, 15, 15, 15, 15 |
| ezjev B, desde el final de la época 1 | 1e-5 | 0,654 | 0,849 | 0,809 | 0,692 | 0,839 | 0,716 | 0,644 | 11, 14, 14, 14, 13, 11 |

- Gemma 12B (Calder, job 1303399) es el mejor en seis de las siete métricas; solo DA Fluency queda por debajo de ezjev B. Sus `run.json` están en Calder, `feats-human-cv/runs/gemma/ext15_w0.3_lr1e-5/`. Ajuste final (Calder 1322440, época 13, mediana de las particiones): SimpEval 2022 τ 0,315 [0,25; 0,38], el mejor de FEATS, empatado con SIMPLE (0,314). Rankings de los anotadores: [[08-avance]].
- **E5 A (1 cabeza)** (Calder, job 1325081, 37 min) empata con E5 B en τ ASSET (0,580 frente a 0,584), Meaning y Fluency, y gana en simplicity (DA 0,673 frente a 0,638; Likert 0,668 frente a 0,629). Parten de checkpoints de 06 distintos ([[06-avance]]). Ajuste final (job 1328156, época 15): [[08-avance]].
- **Gemma B (9 cabezas)** (Calder, jobs 1328157 y 1328158, terminados el 24 dic): empata con Gemma A en τ ASSET. Ajuste final con época 14: [[08-avance]].
- **Comparación justa** (Calder, jobs 1328335–38, terminados el 24 dic): E5 A y ezjev B repetidos desde el mismo tipo de checkpoint que su pareja. La validación cruzada casi no cambia.

- E5 mejora en las siete métricas de la tabla respecto a 8 épocas. Las mayores subidas son en simplicity (DA +0,057 y Likert +0,039). El dev elige épocas 14–15 en las seis particiones.
- E5 terminó en Calder (job 1184431). Sus seis `run.json` están en `phase7_feats_training/runs/human_cv_v1/runs/e5/ext15_w0.3_lr1e-6/`.
- ezjev A (job 1184432) y ezjev B (job 1184433) terminaron en Calder; sus `run.json` están en `runs/ezjev/` y `runs/ezjevb/` (`ext15_w0.3_lr1e-5`).
- ezjev A también mejora con 15 épocas, pero menos que E5 (τ ASSET 0,644 → 0,655).
- ezjev B empata con A en τ ASSET (0,652 frente a 0,655) y gana en Fluency (DA 0,810, Likert 0,719), pero pierde en simplicity (DA 0,711 frente a 0,762) y en Likert Meaning.
- El dev sigue eligiendo épocas 13–15: el tope de 15 todavía limita.
- Las 9 cabezas empatan en la validación cruzada, pero no se transfieren a SimpEval 2022 (0,274 frente a 0,314).

**ezjev B · Ajuste con todos los datos.** Se usarán las 5.031 filas de SimpEval-ASSET, Simplicity-DA y Human-Likert, la opción 3 y η 1e-5. El número de épocas será la mediana de las seis mejores épocas según dev, redondeada hacia arriba. Calder (job 1189803) entrenó y evaluó el modelo: **τ SimpEval 2022 = 0,274 [0,21; 0,34]**, por debajo de ezjev de 1 cabeza (0,314). Rankings de los anotadores: [[08-avance]]. La copia de Aire (10118184) se canceló. El checkpoint se evaluará en SimpEval 2022 (τ de Kendall, IC 95 % por bootstrap de originales) y en los rankings de los anotadores (export del 14 dic, con OVERALL y con la nota del eje). Salida: `phase7_feats_training/runs/human_cv_v1/final_ezjevb/`.

**Experimento B · Ajuste final de la variante A.** Para cada modelo se promedia el criterio de selección en dev de las seis particiones por época y se elige la mayor media (en empate, la primera época). E5 seleccionó la época 15. ezjev también seleccionó la época 15. Resultados en SimpEval 2022: E5 0,296, ezjev 0,314. Cada ajuste usa las 5.031 filas humanas y guarda un checkpoint. Véanse la cola y los resultados en [SimpEval 2022 de la etapa 08](08-avance.md).

---

**Experimento: cómo calcular OVERALL (21 dic, Aire, jobs 10167840–43).** Parte del checkpoint de 06 de cada modelo, con las mismas 6 particiones y la nota global de SimpEval-ASSET como objetivo. CV = τ en SimpEval-ASSET (media de las 6 particiones de test); 2022 = τ en SimpEval 2022 tras ajustar con todos los datos.

| Forma de calcular OVERALL | E5 (CV / 2022) | ezjev 1 cabeza | ezjev 9 cabezas | Gemma |
|---|---|---|---|---|
| Media de los 9 ejes (sin entrenar) | 0,409 / 0,260 | 0,435 / 0,247 | 0,469 / 0,216 | 0,429 / 0,217 |
| Combinación lineal de los 9 ejes (ridge, 9 pesos) | 0,414 / 0,241 | 0,430 / 0,251 | 0,477 / 0,207 | 0,458 / 0,157 |
| 10.ª cabeza con el cuerpo congelado (ridge sobre el embedding) | 0,489 / 0,215 | 0,576 / 0,174 | 0,604 / 0,200 | 0,621 / 0,228 |
| **10.ª cabeza con todo el modelo entrenado** (Experimento B) | **0,584 / 0,296** | **0,655 / 0,314** | 0,652 / 0,274 | **0,686 / 0,315** |

- Gana entrenar la 10.ª cabeza con el modelo completo, en CV y en SimpEval 2022.
- La cabeza con el cuerpo congelado aprende SimpEval-ASSET pero no se transfiere a SimpEval 2022.
- Combinar los 9 ejes no pasa de 0,26 en SimpEval 2022, el nivel de los modelos sin ajuste.
- Se descarta la media armónica.
- Código: `phase7_feats_training/src/overall_exp.py` (feats-codex-02). Datos: `phase7_feats_training/runs/overall_v1/<modelo>/fit.json`.

---

**Ajuste con la mitad de los rankings de los anotadores (Calder, jobs 1375314–26, terminado el 27 dic).** Modelos de 1 cabeza: E5, ezjev y Gemma, desde los mismos checkpoints de 06 que los modelos actuales.

- **Datos:** los 3 conjuntos (5.031 filas) + 428 ítems de los anotadores. Los otros 430 son solo test. Partición: `partition_v1` del export del 26 dic.
- **Qué aprende:** el orden entre versiones del mismo ítem (pérdida de ranking); los rankings no tienen nota absoluta.
- **Dos variantes:** `axis` enseña el orden solo a la nota del eje del ítem; `both` también a OVERALL.
- **Época:** validación cruzada de 6 particiones, hasta 15 épocas. Al criterio de dev se suman el τ con los anotadores por eje y por OVERALL.
- **Preguntas:** (1) ¿mejora FEATS al aprender también de nuestros anotadores? (2) ¿conviene enseñar ese orden solo a la nota del eje, o también a OVERALL?
- **Hipótesis (antes de ver resultados):** es mejor solo el eje, porque los anotadores ordenaron las versiones solo según ese eje.
- **Regla para elegir variante (corregida el 26 dic, antes de ver resultados):** mayor media en dev, en las 6 particiones, de τ SimpEval-ASSET, Meaning y Fluency (DA y Likert) y τ con los anotadores por eje. No cuenta el τ de OVERALL con los anotadores: favorecería a `both`, que se entrena justo con ese orden. Ese τ sí entra en la elección de la época, igual en las dos variantes.
- **Comparación:** modelo actual frente a los nuevos, en la mitad de test y en SimpEval 2022.
- Código: `build_annotator_folds.py` y `train_human_cv.py` (feats-codex-02). Salida: Calder, `feats-human-cv/ann_v1/`.
- **Resultado de la regla** (media en dev, `axis` / `both`): Gemma 0,787 / 0,783; ezjev 0,763 / 0,761; E5 0,723 / 0,727. Diferencias pequeñas.
- **Respuestas:** (1) sí, mejora la nota por eje; (2) la hipótesis se cumple en Gemma; en ezjev y E5 no hay diferencia clara. Decidido (27 dic): solo eje en los tres. Resultados de test: [[08-avance]].
- Copia local de resultados: `phase7_feats_training/runs/human_cv_v1/ann_v1/` (`paired_report.py`, `paired_report.json`). Checkpoints: Calder, `feats-human-cv/ann_v1/final/<modelo>/<variante>/checkpoint`.
