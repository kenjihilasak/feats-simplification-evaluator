# Status (27 dic 2026)
*Se actualiza con cada cambio, como mucho una vez al día. Las cifras por fuente están en [[data-inventory]].*

## Dónde estamos
| Idioma | Etapa actual | Siguiente |
|---|---|---|
| EN, ES, IT, FR, CA, RU | 06–08: E5 y ezjev con época completa, ajustados y evaluados (ezjev ajustado τ 0,310 en SimpEval 2022; REFeREE 0,296). Gemma ajustado τ 0,299. Rankings de los anotadores (14 dic, 704 ítems): FEATS gana a SIMPLE, REFeREE y LENS-SALSA (Gemma τ 0,61 vs SIMPLE 0,42); EXPL invertido para todos. [Experimento A](../pipeline/avance/07-avance.md) ajustó solo con SimpEval-ASSET y eligió la época con un único dev de 480 filas. [Experimento B](../pipeline/avance/07-avance.md) añade Simplicity-DA y Human-Likert y usa validación cruzada en seis particiones por original. En B, la validación cruzada a 15 épocas terminó (τ ASSET: Gemma A 0,686, Gemma B 0,685, ezjev A 0,655, ezjev B 0,652, E5 B 0,584, E5 A 0,580). Ajuste final con todos los datos, [SimpEval 2022](../pipeline/avance/08-avance.md): Gemma B 0,324, Gemma A 0,315, ezjev A 0,314, ezjev B 0,274, E5 B 0,296 (SIMPLE 0,314). OVERALL = nota ajustada con datos humanos (10.ª cabeza o prompt OVERALL); se descarta combinar los 9 ejes. Solo inglés (99 casos, OVERALL): Gemma 0,61, ezjev 0,55, SIMPLE 0,53 | 1 cabeza (decidido el 26 dic, [comparación](../pipeline/avance/08-avance.md)); mitad de los rankings de los anotadores en el ajuste humano (export del 26 dic: 963 evaluados de 1.793; partición `partition_v1` creada, en `phase6_degraded_corpus/runs/annotation_v3/exports/2026-12-26/`, [ajuste terminado](../pipeline/avance/08-avance.md): sube la nota por eje, SimpEval 2022 igual; decidido el 27 dic: solo eje); modo con referencia; audiencia en el prompt; benchmark de batch en H200; revisar EXPL y SYNT; modelo de 8 idiomas |
| AR | 04 Degradar: falta reglas (relanzado en 4 partes) | 05 Filas |
| ZH | 04: código portado, prueba con ejes en 0 | Arreglar y lanzar degradaciones |
| CA | Solo 122 originales | Decidir si se busca texto web |

## Decisiones pendientes
- **03:** ¿filtro de complejidad de la simplificación? Hoy no se aplica.
- **05 (decidido 9 dic):** entran WikiAuto y ASSET, no Vikidia. Falta degradarlas.
- **06 (decidido 9 dic):** Gemma 1 época, E5 3 épocas; primer modelo con EN, ES, IT, FR, CA y RU, **solo simplificaciones B1** (IQ<70 guardadas); luego comparar con 8 idiomas.
- **06 (decidido 9 dic):** tope de 30.000 filas por idioma × eje.
- **06 (decidido 10 dic):** sin parada por paciencia; época completa y checkpoint elegido con dev humano reservado. Falta decidir qué datos humanos forman ese dev.
- **ZH:** revisión humana de Faruk recibida (`human_review_zh.xlsx`): mejor simplificación por grupo.
- **04:** Explanation casi vacío en todos los idiomas (EN 1.162, ES 140, IT 215, FR 191); Syntactic Change muy bajo fuera de EN: revisar antes de entrenar.
- **01:** ZH, AR, RU usan los filtros comunes sin prueba de ajuste: leer una muestra.
- **CA:** ¿buscar texto web o seguir con 122?

## Más adelante
- Rankings de los anotadores por eje como entrenamiento (5-fold).
- Ejemplos malos reales de Carlo (solo evaluación).
