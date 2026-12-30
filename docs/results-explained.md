# Resultados explicados

Guía de lectura. Las tablas están en `phase7_feats_training/docs/reports/pipeline_v1_results.md`.

**Qué es FEATS.** Un evaluador que da nueve notas a una simplificación, una por eje. Aprendió con ejemplos estropeados a propósito, no con notas humanas ([[04-degrade-by-axis]]).

**Cómo se comprueba.** Se mira si ordena las simplificaciones como las personas ([[kendall-tau-and-bootstrap]]).

## Tres preguntas distintas

1. **¿Cada eje mide lo suyo?** ([[v1-r4-per-axis-evaluation]])
   - Meaning: sí, comparable a NLI o mejor. REFeREE no lo capta en SimpEval 2022.
   - Fluency: sí en los datos antiguos, cerca de CoLA. En SimpEval 2022 las propias personas apenas coinciden.
   - Synonymy y Syntactic Change: señal parcial. Explanation: débil.
   - Omission y Modulation: no.
   - Compression e Illocution: no hay datos externos para saberlo.
   - En las estrategias puede que se mida cuánto se editó, no lo bien que se hizo ([[net-effect-and-quality]]).

2. **¿La media de los 9 ejes predice la calidad general?** Poco: queda por debajo de REFeREE y LENS-SALSA. Es una comparación indirecta, porque nadie enseñó a los ejes a predecir esa nota ([[08-evaluation]]).

3. **¿Y si se entrena con notas generales humanas?** Mejora: supera a LENS-SALSA y queda al nivel de REFeREE ([[08-evaluation]]). El precio es que en Gemma y ezjev las nueve notas se vuelven casi iguales ([[axis-collapse]]).

## Qué concluir

Hoy hay un buen evaluador de Meaning y un buen evaluador general, pero **no** uno fiable de las siete estrategias. Tres épocas en vez de parada temprana no cambiaron esto ([[v1-r2-three-epoch-control]]).
