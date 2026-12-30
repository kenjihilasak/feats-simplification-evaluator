# 06 · Entrenamiento sintético — Avance
*Actualizado: 24 dic 2026*

**Primer modelo:** EN, ES, IT, FR, CA, RU · solo simplificaciones B1 · tope 30.000 filas por idioma × eje (866.293 filas de entrenamiento) · semilla 17.

**Prueba corta (4.000 filas)**

| Modelo | s / 1.000 filas | Kendall τ dev (900) | Estimado completo |
|---|---:|---:|---:|
| Gemma 12B (QLoRA, 1 época) | 114 | 0,878 | 27 h |
| ezjev 4B (QLoRA, 1 época) | 73 | 0,824 | 18 h |
| E5 (3 épocas) | 6,4 por época | 0,733 | 5 h |

**Entrenamiento (9 dic, `runs/production_v1/train_6lang_b1_cap30k/`):** terminado, pero la parada temprana (patience 2) cortó cada modelo tras ver solo el 2–8 % de los grupos: el dev sintético se satura en ~0,95.

| Modelo | Duración | Grupos vistos | Mejor τ dev |
|---|---:|---:|---:|
| Gemma 12B | 41 min | ~4.500 | 0,953 |
| ezjev 4B | 41 min | ~6.000 | 0,964 |
| E5 | 5 min | ~2.800 | 0,961 |

| Eje (τ dev) | Gemma | ezjev | E5 |
|---|---:|---:|---:|
| Compression | 0,99 | 0,97 | 1,00 |
| Explanation | 0,77 | 0,84 | 0,84 |
| Fluency | 0,95 | 0,94 | 0,94 |
| Illocution | 0,79 | 0,84 | 0,83 |
| Meaning | 0,93 | 0,98 | 0,94 |
| Modulation | 0,99 | 1,00 | 0,98 |
| Omission | 1,00 | 1,00 | 1,00 |
| Synonymy | 0,98 | 0,99 | 0,99 |
| Syntactic Change | 1,00 | 1,00 | 0,99 |

**Decidido (10 dic):** no se usa parada por paciencia. Siguiente: reentrenar la época completa (Gemma ~27 h, ezjev ~18 h, E5 ~5 h) y elegir el checkpoint con un dev humano reservado.

**Época completa con checkpoints (11 dic), τ dev sintético:**

| Modelo | Duración | Checkpoints | τ final | Rango τ |
|---|---|---:|---:|---|
| E5 (3 épocas) | 3 h 37 min | 12 | 0,975 | 0,968–0,975 |
| ezjev (1 época) | 18 h 56 min | 10 | 0,975 | 0,964–0,982 |
| Gemma (1 época) | 28 h 18 min | 10 | 0,972 | 0,972–0,981 |

**τ dev sintético por checkpoint (época completa):**

| Grupos vistos | ezjev | Gemma |
|---:|---:|---:|
| 40.000 (10 %) | 0,976 | 0,973 |
| 80.000 | 0,976 | 0,975 |
| 120.000 | 0,979 | 0,980 |
| 160.000 | 0,982 | 0,978 |
| 200.000 | 0,978 | 0,979 |
| 240.000 | 0,980 | 0,972 |
| 280.000 | 0,964 | 0,981 |
| 320.000 | 0,982 | 0,978 |
| 360.000 | 0,977 | 0,978 |
| 393.434 (fin) | 0,975 | 0,972 |

E5 (3 épocas, cada 120.000 grupos): 0,968 → 0,973 → 0,972 → 0,972 (fin ép. 1) → 0,970 → 0,972 → 0,975 → 0,972 (fin ép. 2) → 0,972 → 0,971 → 0,974 → 0,975 (fin ép. 3).

Con el 10 % de la época ya está en ~0,97 y después solo oscila ±0,01: eso es "saturado".

**τ dev sintético por eje, fin del entrenamiento:**

| Eje | E5 (ép. 3) | ezjev | Gemma |
|---|---:|---:|---:|
| Compression | 1,00 | 0,98 | 1,00 |
| Explanation | 0,96 | 1,00 | 0,96 |
| Fluency | 0,98 | 0,97 | 0,98 |
| Illocution | 0,84 | 0,84 | 0,85 |
| Meaning | 0,97 | 0,98 | 0,96 |
| Modality | 1,00 | 1,00 | 0,99 |
| Omission | 1,00 | 0,99 | 0,99 |
| Synonymy | 0,99 | 1,00 | 0,98 |
| Syntactic Change | 1,00 | 1,00 | 0,99 |

Explanation y Syntactic Change dan ~1,0 en el dev sintético, pero con los anotadores salen invertido y al azar ([[08-avance]]): el problema está en los datos sintéticos de esos ejes, no en el entrenamiento.

El dev sintético ya está saturado (~0,97): no distingue checkpoints. La elección se hace con el ajuste humano y SimpEval ([[07-avance]], [[08-avance]]).

**La otra variante de cada modelo (Calder, 24 dic).** Mismos datos y ajustes; solo cambia el número de cabezas ([[heads]]).

| Modelo | Job | Duración | Mejor τ dev | Dónde cae el mejor dev |
|---|---|---:|---:|---|
| ezjev B (9 cabezas) | 1142873 | — | 0,980 | 61 % de la época |
| E5 A (1 cabeza) | 1324158 | 2 h 01 min | 0,981 | época 3 (81 %) |
| Gemma B (9 cabezas) | 1324157 | 21 h 13 min | 0,980 | 25 % de la época |

- Los tres jobs figuran FAILED solo porque el último paso buscaba git, que no está en Calder. Los checkpoints están completos y el paso ya está corregido.
- **Ojo, punto de partida de 07:** E5 A, ezjev B y Gemma A y B parten del checkpoint con mejor dev. ezjev A parte del final de la época 1 y E5 B del final de la época 2. En ezjev y E5, comparar A con B mezcla cabezas y checkpoint.

**Después:** modelo con 8 idiomas (cuando terminen AR y ZH) para comparar.
