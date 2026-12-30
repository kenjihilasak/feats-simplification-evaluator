# Inventario de datos (9 dic 2026)

Una fila por idioma × fuente; la web, desglosada por tipo de sitio.

**Pool v3** (filtros del v2 + comillas o paréntesis sin cerrar + corte de frases corregido + Vikidia readmitido como originales): EN, ES, IT, FR y CA. ZH, AR y RU ya en v3 (9 dic), con los mismos filtros; las filas por fuente de abajo siguen siendo del v2 para estos tres idiomas. Se actualiza cada vez que cambian los datos, como mucho una vez al día.

**Columnas**
- **Clase:**
  - **Curado:** corpus públicos de simplificación, con simplificación humana.
  - **Web:** solo originales.
- **Phase 2b, todos:** pares (original, simplificación humana) limpiados en Phase 2a y deduplicados en Phase 2b (`base_textrepair_v1`).
- **Phase 2b, curados:** subconjunto cuya simplificación pasó el filtro de Phase 2a: similitud LaBSE 0,62–0,95 con el original y clasificada como simple (`target_simple_textrepair_v1`). Solo de estos se usa la simplificación humana como positivo.
- **Pool v2 / v3:** originales que pasan los filtros acordados con Serge: 20–40 palabras (chino: 50–100 caracteres), entidades < 20 % y < 5, sin diccionarios, basura web ni duplicados, y fuera la evaluación. Toma los originales de todos los pares, por eso a veces supera a «curados».
- **% del pool:** peso de la fila dentro del pool de su idioma.
- **En proceso para entrenar:** originales elegidos para el lote de producción actual (inglés: 100K, ver [[production-en-v1]]).
- **Tipo de sitio:** se deduce del nombre del host con reglas, por eso «otros» es grande.

| Idioma | Fuente | Clase | Tipo de texto | Phase 2b, todos | Phase 2b, curados | Pool actual (v3; ZH, AR, RU: v2) | % del pool del idioma | En proceso para entrenar ([[production-en-v1]]) | Etapas |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| EN | WikiAutoEN | Curado | Enciclopedia (Wikipedia ↔ Simple Wikipedia) | 332.007 | 71.068 | 53.501 | 6,0 % | 14.999 | v1: 01–08 · v2: pool, pilot v3 · **pool v3** |
| EN | ASSET | Curado | Enciclopedia (Wikipedia, simplificada por personas) | 14.192 | 1.864 | 2 | <0,1 % | 0 | v1: 01–08 · v2: pool, pilot v3 · **pool v3** |
| EN | Wikipedia-Vikidia | Curado | Enciclopedia (Wikipedia ↔ Vikidia infantil) | 2.432 | 677 | 10 (readmitido como originales) | <0,1 % | 1 | v1: 01–08 · **pool v3** |
| EN | OpenWebText | Web | Web: OpenWebText (enlazado desde Reddit: noticias, blogs, opinión) | — | — | 834.397 | 94,0 % | 85.000 | v1: 01–08 · v2: pool, pilot v3 · **pool v3** |
| **EN total** |  |  |  |  |  | **887.910** | 100 % | **100.000** |  |
| ES | Wikipedia-Vikidia | Curado | Enciclopedia (Wikipedia ↔ Vikidia infantil) | 6.204 | 1.881 | 1.733 (readmitido como originales) | 0,3 % | — | **pool v3** |
| ES | iDEM | Curado | Información pública, Lectura Fácil | 285 | 49 | reservado | — | — | Solo evaluación |
| ES | source-corpora/es-8 | Web | Web: otros | — | — | 384.190 | 75,2 % | — | v2: pool, pilot v3 · **pool v3** |
| ES | source-corpora/es-8 | Web | Web: noticias | — | — | 61.962 | 12,1 % | — | v2: pool, pilot v3 · **pool v3** |
| ES | source-corpora/es-8 | Web | Web: blogs | — | — | 32.452 | 6,4 % | — | v2: pool, pilot v3 · **pool v3** |
| ES | source-corpora/es-8 | Web | Web: educación o gobierno | — | — | 17.991 | 3,5 % | — | v2: pool, pilot v3 · **pool v3** |
| ES | source-corpora/es-8 | Web | Web: comercio y reseñas | — | — | 9.094 | 1,8 % | — | v2: pool, pilot v3 · **pool v3** |
| ES | source-corpora/es-8 | Web | Web: foros | — | — | 3.599 | 0,7 % | — | v2: pool, pilot v3 · **pool v3** |
| **ES total** |  |  |  |  |  | **511.021** | 100 % | — |  |
| IT | PaCCSS-IT | Curado | Administrativo y legal | 55.742 | 2.459 | 86 | <0,1 % | — | **pool v3** |
| IT | Wikipedia-Vikidia | Curado | Enciclopedia (Wikipedia ↔ Vikidia infantil) | 8.602 | 1.620 | 1.874 (readmitido como originales) | 0,4 % | — | **pool v3** |
| IT | Terence | Curado | Cuentos infantiles | 403 | 22 | 87 | <0,1 % | — | **pool v3** |
| IT | iDEM | Curado | Información pública, Lectura Fácil | 309 | 102 | 40 | <0,1 % | — | **pool v3** |
| IT | AdminIt | Curado | Administrativo | 134 | 3 | 17 | <0,1 % | — | **pool v3** |
| IT | Teacher | Curado | Educación | 117 | 27 | 37 | <0,1 % | — | **pool v3** |
| IT | SimpitikiWiki | Curado | Enciclopedia | 25 | 3 | 0 | — | — | No pasa los filtros |
| IT | source-corpora/it-8 | Web | Web: otros | — | — | 423.966 | 82,9 % | — | v2: pool, pilot v3 · **pool v3** |
| IT | source-corpora/it-8 | Web | Web: noticias | — | — | 46.949 | 9,2 % | — | v2: pool, pilot v3 · **pool v3** |
| IT | source-corpora/it-8 | Web | Web: blogs | — | — | 17.719 | 3,5 % | — | v2: pool, pilot v3 · **pool v3** |
| IT | source-corpora/it-8 | Web | Web: educación o gobierno | — | — | 11.874 | 2,3 % | — | v2: pool, pilot v3 · **pool v3** |
| IT | source-corpora/it-8 | Web | Web: comercio y reseñas | — | — | 7.687 | 1,5 % | — | v2: pool, pilot v3 · **pool v3** |
| IT | source-corpora/it-8 | Web | Web: foros | — | — | 1.148 | 0,2 % | — | v2: pool, pilot v3 · **pool v3** |
| **IT total** |  |  |  |  |  | **511.484** | 100 % | — |  |
| RU | RuWikiLarge | Curado | Enciclopedia | 142.599 | 18.261 | 31.381 | 6,9 % | — | v2: pool, pilot v3 |
| RU | RSSE | Curado | Enciclopedia | 5.788 | 347 | 330 | 0,1 % | — | v2: pool, pilot v3 |
| RU | RuAdaptEncy | Curado | Enciclopedia infantil | 1.498 | 130 | 259 | 0,1 % | — | v2: pool, pilot v3 |
| RU | RuAdaptFairytales | Curado | Cuentos | 171 | 16 | 11 | <0,1 % | — | v2: pool, pilot v3 |
| RU | source-corpora/ru-8 | Web | Web: otros | — | — | 381.995 | 84,5 % | — | v2: pool, pilot v3 |
| RU | source-corpora/ru-8 | Web | Web: noticias | — | — | 22.598 | 5,0 % | — | v2: pool, pilot v3 |
| RU | source-corpora/ru-8 | Web | Web: comercio y reseñas | — | — | 5.999 | 1,3 % | — | v2: pool, pilot v3 |
| RU | source-corpora/ru-8 | Web | Web: educación o gobierno | — | — | 4.240 | 0,9 % | — | v2: pool, pilot v3 |
| RU | source-corpora/ru-8 | Web | Web: foros | — | — | 3.166 | 0,7 % | — | v2: pool, pilot v3 |
| RU | source-corpora/ru-8 | Web | Web: blogs | — | — | 1.849 | 0,4 % | — | v2: pool, pilot v3 |
| **RU total** |  |  |  |  |  | **451.828** | 100 % | — |  |
| FR | WikiLargeFR | Curado | Enciclopedia | 148.924 | 11.673 | 37.883 | 64,7 % | — | **pool v3** |
| FR | Wikipedia-Vikidia | Curado | Enciclopedia (Wikipedia ↔ Vikidia infantil) | 93.489 | 19.295 | 20.628 (readmitido como originales) | 35,2 % | — | **pool v3** |
| FR | CLEAR | Curado | Médico | 3.333 | 74 | 19 | <0,1 % | — | **pool v3** |
| **FR total** |  |  |  |  |  | **58.530** | 100 % | — |  |
| CA | Wikipedia-Vikidia | Curado | Enciclopedia (Wikipedia ↔ Vikidia infantil) | 390 | 154 | 120 (readmitido como originales) | 98,4 % | — | **pool v3** |
| CA | iDEM | Curado | Información pública, Lectura Fácil | 337 | 78 | 2 | 1,6 % | — | **pool v3** |
| **CA total** |  |  |  |  |  | **122** | 100 % | — |  |
| AR | Saaq al-Bambuu | Curado | Novela | 231 | — | 64 | 0,1 % | — | v2: pool, pilot v3 |
| AR | source-corpora/ar-4 | Web | Web: otros | — | — | 84.721 | 83,4 % | — | v2: pool, pilot v3 |
| AR | source-corpora/ar-4 | Web | Web: noticias | — | — | 7.273 | 7,2 % | — | v2: pool, pilot v3 |
| AR | source-corpora/ar-4 | Web | Web: foros | — | — | 4.758 | 4,7 % | — | v2: pool, pilot v3 |
| AR | source-corpora/ar-4 | Web | Web: blogs | — | — | 2.121 | 2,1 % | — | v2: pool, pilot v3 |
| AR | source-corpora/ar-4 | Web | Web: comercio y reseñas | — | — | 1.582 | 1,6 % | — | v2: pool, pilot v3 |
| AR | source-corpora/ar-4 | Web | Web: educación o gobierno | — | — | 1.075 | 1,1 % | — | v2: pool, pilot v3 |
| **AR total** |  |  |  |  |  | **101.594** | 100 % | — |  |
| ZH | source-corpora/zh-4 (truncado) | Web | Web: otros | — | — | 207.981 | 86,6 % | — | v2: pool, pilot v3 |
| ZH | source-corpora/zh-4 (truncado) | Web | Web: noticias | — | — | 11.653 | 4,9 % | — | v2: pool, pilot v3 |
| ZH | source-corpora/zh-4 (truncado) | Web | Web: educación o gobierno | — | — | 10.232 | 4,3 % | — | v2: pool, pilot v3 |
| ZH | source-corpora/zh-4 (truncado) | Web | Web: blogs | — | — | 4.652 | 1,9 % | — | v2: pool, pilot v3 |
| ZH | source-corpora/zh-4 (truncado) | Web | Web: foros | — | — | 2.931 | 1,2 % | — | v2: pool, pilot v3 |
| ZH | source-corpora/zh-4 (truncado) | Web | Web: comercio y reseñas | — | — | 2.777 | 1,2 % | — | v2: pool, pilot v3 |
| **ZH total** |  |  |  |  |  | **240.226** | 100 % | — |  |

## Regla del 15 % por fuente o sitio (Serge)
La regla se aplica al **seleccionar** los originales de cada idioma, no al pool. Lo que muestra el pool:
- **Ningún sitio web se acerca al 15 %.** El host más frecuente por idioma:

| Idioma | Hosts distintos | Host más frecuente | % del pool |
|---|---:|---|---:|
| ES | 44.170 | es.wikipedia.org | 0,97 % |
| IT | 37.387 | it.wikipedia.org | 0,73 % |
| RU | 43.518 | syntone.ru | 0,55 % |
| AR | 8.526 | www.vb.eqla3.com | 1,24 % |
| ZH | 42.856 | www.jddcow.cn | 0,45 % |

- **EN:** OpenWebText es el 94 % del pool, pero es un agregado de muchos sitios enlazados desde Reddit. No se conoce el host de cada frase.
- **FR y CA no pueden cumplirla:** casi todo viene de una sola fuente (FR: WikiLargeFR 64,7 % tras readmitir Vikidia; CA: Vikidia 98 %). Un volcado web resolvería ambos.
- **Géneros ausentes en todos los idiomas:** salud, recetas o instrucciones, diálogo y ficción para adultos.

## Evaluación (excluida del entrenamiento)
17.344 originales congelados en `evaluation_originals_v3`: SimpEval, iDEM y los ítems de los anotadores (EN 11.600, IT 1.705, FR 1.519, RU 1.480, ES 439, CA 340, AR 46).

## Resumen por etapa (pipeline de producción)
| Idioma | 01 Pool v3 | 01b Lote | 02 Simplificaciones | 03 Buenas | 04 Degradar | 05–08 |
|---|---:|---:|---:|---:|---|---|
| EN | 887.910 | 100.000 | 200.000 | 192.443 | hecho | 06 entrenado |
| ES | 511.021 | 100.000 | 200.000 | 194.000 | hecho | 06 entrenado |
| IT | 511.484 | 100.000 | 200.000 | 193.608 | hecho | 06 entrenado |
| FR | 58.530 | 58.530 | 117.060 | 111.495 | hecho | 06 entrenado |
| CA | 122 | 122 | 244 | 233 | hecho | 06 entrenado |
| RU | 435.662 | 100.000 | 200.000 | 193.504 | hecho | 06 entrenado |
| AR | 98.459 | 98.459 | 196.918 | 183.022 | casi hecho (falta reglas) | pendiente |
| ZH | 240.010 | 94.106 | 188.212 | 181.674 | código portado, en prueba | pendiente |

Detalle de cada etapa: la nota «avance» debajo de cada etapa en el canvas. La v1 (10K EN) está archivada en `docs/archive/pipeline-v1/`.
