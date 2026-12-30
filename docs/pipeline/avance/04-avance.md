# 04 · Avance — Degradar por eje
*Actualizado: 9 dic 2026*

Filas degradadas por eje (entre paréntesis, simplificaciones buenas de entrada).

| Eje | EN (192.443) | ES (194.000) | IT (193.608) | FR (111.495) | CA (233) | RU (193.504) | AR (183.022) | ZH |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Meaning | 518.731 | 376.780 | 424.046 | 241.244 | 505 | 366.785 | 278.765 | sin código |
| Fluency | 757.758 | 83.042 | 190.909 | 94.743 | 143 | 101.484 | 40.398 | sin código |
| Synonymy | 120.634 | 159.937 | 156.171 | 67.961 | 191 | 171.551 reglas + 3.374 graduadas | 678 + reglas corriendo | sin código |
| Omission | 54.539 | 117.294 | 86.662 | 59.743 | 158 | 57.879 reglas + 6.500 graduadas | 1.966 + reglas corriendo | sin código |
| Modulation | 45.045 | 24.813 | 19.377 | 42.381 | 33 | 46.398 | 6.174 | sin código |
| Illocution | 45.494 | 15.386 | 15.065 | 1.226 | 7 | 33.825 | 73.082 | sin código |
| Compression | 27.004 | 28.134 | 29.535 | 11.125 | 22 | 42.306 | 19.127 | sin código |
| Syntactic Change | 70.839 | 2.304 | 2.513 | 1.531 | 2 | 4.235 | 347 | sin código |
| Explanation | **1.162** | **140** | **215** | **191** | **0** | **203** reglas + 42 graduadas | **72** + reglas corriendo | sin código |

Estado: EN, ES, IT, FR y CA terminados. RU terminado (9 dic). AR: graduadas y Compression/Syntactic Change terminadas; el trabajo de reglas superó el límite de 24 h y se relanzó en 4 partes (10 dic). ZH: código portado (prompts, idioma, tokenización por carácter); la prueba de 300 da Meaning, Fluency y Compression, pero Synonymy, Omission, Explanation, Modulation, Illocution y Syntactic Change salen en 0: en revisión.

**Por revisar**
- **Explanation** casi vacío en todos los idiomas.
- **Compression fuera de inglés** solo usa la regla «deshacer la compresión»: la expansión con LLM no encuentra frases candidatas, así que hay menos variedad que en EN.
- **Syntactic Change** muy bajo fuera de EN (~1–2 % de las simplificaciones buenas, frente a 37 % en EN).
- **Illocution en FR** muy bajo (1.226).
- **Fluency** en ES: algún resto de regla inglesa («An arquitectos…»).
- Synonymy, Omission y Explanation suman dos trabajos (reglas + graduadas); puede haber repetidos.

**Duración por trabajo:** reglas 2–3,7 h · graduadas ~2–3 h por parte · Compression + Syntactic Change ~1–2 h por parte (EN: 7,4 h por parte, con expansión LLM).
