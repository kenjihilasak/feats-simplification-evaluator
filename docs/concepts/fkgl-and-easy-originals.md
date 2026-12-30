# FKGL y originales fáciles

**FKGL** (Flesch-Kincaid Grade Level) estima el **curso escolar** necesario para leer un texto. Sale de dos cosas: palabras por frase y sílabas por palabra. Por ejemplo, «The cat sat on the mat and looked at the dog.» da 1,6, y una frase técnica de laboratorio da 15. La fórmula es solo para inglés.

**Original fácil** = el clasificador de complejidad de Phase 2a dice «simple» con poca incertidumbre (SMP < 0,1) **y**, en inglés, FKGL < 10. Es la misma regla del corpus v1.

Los fáciles **no se descartan**: se marcan y alimentan los [[neutral-pairs]] («no hacía falta simplificar → 1»).

**Se aplica en:** [[01-original-pool]] · [[05-training-rows]]

**Código:** `phase6a_positive_generation/src/pool/` (`build_pool.py` calcula FKGL; `mark_difficulty.py` aplica el clasificador)
