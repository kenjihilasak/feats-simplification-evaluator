# Producción EN v1: 100K originales para entrenar (7 dic 2026)

Primer lote del pipeline nuevo, solo en inglés. Sale del [[01-original-pool]] v3 (887.910 originales) por la etapa [[01b-batch-selection]] y recorre el pipeline de producción (01–08).

## Cómo se eligieron
- **Tamaño:** 100K originales × 2 audiencias (B1 y CI < 70) = 200K simplificaciones. Se eligió para que generar y entrenar quepa en menos de 12 horas.
- **Regla del 15 % (Serge):**
  - Wikipedia, que es una sola fuente, aporta como mucho el 15 %.
  - Ningún tema web pasa del 15 %.
  - Como mucho 2 frases por documento web.
- **Tema web:** OpenWebText no trae URL, así que cada documento recibe un tema contando palabras clave en sus primeros 3.000 caracteres. Es aproximado: al leer 100 frases salieron errores, como un texto sobre Israel en «Deportes».
- Semilla 20261207. Script: `phase6a_positive_generation/runs/production_en_v1/select.py`.

## Distribución

| Tipo de texto | Clase | Disponible en pool v3 | Seleccionado | % de los 100K | % de lo disponible |
|---|---|---:|---:|---:|---:|
| Enciclopedia (Wikipedia: WikiAutoEN 14.999, Vikidia 1) | Curado | 53.513 | 15.000 | 15,0 % | 28 % |
| Otros (sin tema claro) | Web (OpenWebText) | 125.357 | 10.129 | 10,1 % | 8 % |
| Política y derecho | Web (OpenWebText) | 185.284 | 10.129 | 10,1 % | 5 % |
| Sociedad y opinión | Web (OpenWebText) | 134.551 | 10.129 | 10,1 % | 8 % |
| Deportes | Web (OpenWebText) | 114.712 | 10.129 | 10,1 % | 9 % |
| Ciencia y salud | Web (OpenWebText) | 65.720 | 10.128 | 10,1 % | 15 % |
| Cultura y entretenimiento | Web (OpenWebText) | 59.687 | 10.128 | 10,1 % | 17 % |
| Economía y empresa | Web (OpenWebText) | 58.923 | 10.128 | 10,1 % | 17 % |
| Tecnología | Web (OpenWebText) | 68.321 | 10.128 | 10,1 % | 15 % |
| Juegos y aficiones | Web (OpenWebText) | 21.842 | 3.972 | 4,0 % | 18 % |
| **Total** | | **887.910** | **100.000** | **100 %** | **11 %** |

«Juegos y aficiones» queda por debajo de su cuota porque el límite de 2 frases por documento la frena: sus frases se concentran en pocos documentos.

## Calidad
Lectura de 100 frases al azar: **~95 % útiles**. Las que no sirven son un número de lista mal cortado («…structure. 2.»), una línea de código y una frase con errores de gramática.

## Estado (8 dic)
| Paso | Estado | Resultado |
|---|---|---|
| 01b Selección | Hecha | 100.000 originales |
| 02 Simplificaciones (Gemma 4 31B, prompt `strict`, temperatura 0, B1 + CI < 70) | Hecha (~40 min, 2 lotes) | 200.000 |
| 03 Filtro: formato + NLI laxo (descarta solo contradicción ≥ 0,5 en cualquier sentido) | Hecho | **192.443 simplificaciones buenas** (−7.382 contradicción, −175 formato) |
| 04 Degradaciones: reglas | Hecho | ver tabla |
| 04 Degradaciones: graduadas con LLM (4 lotes) | Hecho | ver tabla |
| 04 Degradaciones: Compression y Syntactic Change | Relanzado: el primer intento generó todo (1,29 M candidatos) pero se quedó sin tiempo al puntuar; ahora solo puntúa (trabajo 9908212, límite 48 h) | — |
| 05 Filas, 06 entrenamiento, 07 ajuste con humanos, 08 evaluación | Pendiente | — |

### Simplificaciones buenas
| | B1 | CI < 70 | Total |
|---|---:|---:|---:|
| Simplificaciones buenas | 96.464 | 95.979 | 192.443 |

Split por original (10 % dev): train 172.663 · dev 19.780.

### Degradaciones obtenidas
| Eje | Ruta | Filas |
|---|---|---:|
| Synonymy | reglas (+ LLM) | 120.634 |
| Omission | reglas (+ LLM) | 54.539 |
| Explanation | reglas (+ LLM) | **1.162** |
| Meaning | graduada | 518.731 |
| Fluency | graduada | 757.758 |
| Illocution | LLM + control | 45.494 |
| Modulation | LLM | 45.045 |
| Compression, Syntactic Change | reglas + LLM | pendiente |

**Por revisar:**
- **Explanation sale muy baja** (≈0,6 % de las simplificaciones buenas). Hay que ver si las simplificaciones de Gemma casi nunca dejan sitio para insertar una explicación.
- **Marca de originales fáciles incompleta:** las simplificaciones buenas se crearon mientras aún se marcaba la dificultad, y 89.477 quedaron sin etiqueta. Se completa al construir las filas de entrenamiento con `pool_v3/en.marked.jsonl` (1.218 ya marcados como fáciles).

**Código:**
- selección: `phase6a_positive_generation/runs/production_en_v1/select.py`
- filtro (03): `phase6a_positive_generation/src/pilot/to_positives.py`
- trabajos: `runs/production_en_v1/jobs/`
- degradaciones: `phase6_degraded_corpus/` (rama `codex/audience-multilingual-smoke`)
- salidas: `runs/production_en_v1/degradations/`
