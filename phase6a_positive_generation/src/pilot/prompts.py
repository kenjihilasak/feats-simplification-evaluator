"""Minimal audience prompts proposed by Serge (Nov 2026), with the output-language clause on all three (option b)."""
from __future__ import annotations

LANGUAGE_NAMES = {"en": "English", "es": "Spanish", "it": "Italian", "ru": "Russian", "fr": "French", "ca": "Catalan",
                  "ar": "Arabic", "zh": "Chinese"}
ARTICLE = {"en": "an", "es": "a", "it": "an", "ru": "a", "fr": "a", "ca": "a", "ar": "an", "zh": "a"}  # "an English child", "a Spanish child"

TEMPLATES = {
    "iq70": "Please simplify this sentence for someone with IQ of 70 keeping the output in {language}:",
    "b1": "Please simplify this sentence for a learner of {language} with B1 CEFR proficiency keeping the output in {language}:",
    "child": "Please simplify this sentence for {article} {language} child who is 9-12 years old keeping the output in {language}:",
}
AUDIENCES = tuple(TEMPLATES)


PROMPT_VARIANTS = ("minimal", "strict")  # strict = minimal + one output-format line (agreed 26 Nov 2026)


def render(audience: str, lang: str, sentence: str, variant: str = "minimal") -> str:
    head = TEMPLATES[audience].format(language=LANGUAGE_NAMES[lang], article=ARTICLE[lang])
    if variant == "strict":
        head = head.rstrip(":") + ". Output only the simplified text:"
    return f"{head}\n\n{sentence}"


def requests(originals: list[dict], variant: str = "minimal") -> list[dict]:
    """One request per (original, audience), in a fixed order."""
    return [
        {"request_id": f"{o['item_id']}:{a}", "item_id": o["item_id"], "language": o["language"],
         "audience": a, "original": o["original"], "prompt_variant": variant, "prompt": render(a, o["language"], o["original"], variant)}
        for o in originals for a in AUDIENCES
    ]
