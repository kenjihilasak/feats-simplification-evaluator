# SALSA

Conjunto de datos con **juicios humanos sobre cada edición** de una simplificación (Heineman et al., EMNLP 2023). No da una nota general: dice qué se cambió y si ese cambio ayuda.

**Cómo es:** tres personas revisan cada simplificación, marcan cada edición y la valoran.

| Edición en SALSA | Eje de FEATS |
|---|---|
| Sustitución con el mismo significado | Synonymy |
| Eliminación | Omission |
| Elaboración, repetición, contenido irrelevante | Explanation |
| Cambio de estructura, división de frases | Syntactic Change |
| Reordenamiento | Modulation |
| Información distinta, error factual, contradicción, eliminación de algo importante | Meaning (errores) |
| — | Compression e Illocution no tienen equivalente |

**Por qué nos sirve:** es la única fuente externa que usamos para evaluar estrategias por separado. Sus originales no están en nuestro entrenamiento sintético.

**Límites:** la correspondencia con los ejes es nuestra y parcial. Juzga lo que se hizo, no lo que faltó. No confundir con **LENS-SALSA**, que es una métrica automática entrenada con estos datos.

**Se aplica en:** [[08-evaluation]] · antes en [[v1-r4-per-axis-evaluation]] · Ver [[net-effect-and-quality]]

**Código:** `phase7_feats_training/`
