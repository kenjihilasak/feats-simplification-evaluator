"""Extract the simplification from raw model output and flag format failures.

The prompts are minimal (no output-format instruction), so models add preambles, markdown,
alternatives or explanations. We extract conservatively and flag instead of guessing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/scratch/pjbd103/feats-simplification-evaluator/phase6a_positive_generation/runs/audience_multilingual_smoke/deps")
import langid  # noqa: E402

langid.set_languages(["en", "es", "it", "ru", "fr", "pt", "de", "ca", "ar", "fa", "ur", "zh", "ja"])

PREAMBLE = re.compile(
    r"^(sure|okay|ok|certainly|of course|here(?:'s| is| are)|claro|aquí|aqui|por supuesto|esta es|ecco|certo|"
    r"ecco a te| certamente|вот|конечно|упрощ[её]нн|simplified|simpler|versi[oó]n|versione|para un|per un|for a|"
    r"for someone|para alguien|per qualcuno|для )[^\n]*[:：]\s*$", re.I)
TRAILER = re.compile(
    r"^\s*(\*\*)?(here(?:'s| is) (?:a breakdown|why|what)|to help me|i hope|let me know|would you like|"
    r"breakdown of|why this|key changes|ecco perch[eé]|ecco cosa|perch[eé] |aqu[ií] (?:est[aá] )?(?:por qu[eé]|el desglose)|"
    r"por qu[eé] |desglose|вот почему|почему |что я изменил|пояснение|"
    r"explanation|explanations|changes|changes made|why|notes?|key changes|what i changed|"
    r"explicaci[oó]n|cambios|nota|spiegazione|modifiche|note|объяснение|пояснени|изменения|примечание)\b[^\n]*", re.I)
OPTION = re.compile(r"^\s*(\*\*)?(option|opci[oó]n|opzione|вариант|version|versi[oó]n|versione)\s*\d", re.I)
INLINE_NOTE = re.compile(  # meta-commentary left inside the same paragraph as the simplification
    r"\(\s*\*?\s*(note|nota|примеч)|\*\(|(?:^|\s)\*?(note|nota|примечани[ея])\s*\*?[:：]|qu[eé] cambios|"
    r"что (было )?изменено|key changes|changes made|cambios realizados|ho semplificato|i (replaced|changed|simplified)\b",
    re.I)
BULLET = re.compile(r"^\s*([-*•]|\d+[.)])\s+")


def clean_line(s: str) -> str:
    s = re.sub(r"\*\*|__|^#+\s*", "", s).strip()
    s = re.sub(r"^[>\s]+", "", s)
    if len(s) >= 2 and s[0] in "\"“«'" and s[-1] in "\"”»'":
        s = s[1:-1].strip()
    return s


def extract(raw: str) -> tuple[str, list[str]]:
    flags: list[str] = []
    lines = [l for l in raw.replace("\r", "").split("\n")]
    # cut trailing explanation / separator blocks
    for i, l in enumerate(lines):
        if i > 0 and (TRAILER.match(l) or l.strip() in {"---", "***", "___"}):
            lines = lines[:i]
            flags.append("trailing_explanation_removed")
            break
    lines = [l for l in lines if l.strip()]
    if lines and PREAMBLE.match(clean_line(lines[0])):
        lines = lines[1:]
        flags.append("preamble_removed")
    if sum(bool(OPTION.match(l)) for l in lines) >= 2:
        flags.append("multiple_versions")
    body = [clean_line(l) for l in lines]
    if any(BULLET.match(l) for l in lines):
        flags.append("list_format")
        body = [BULLET.sub("", b) for b in body]
    text = " ".join(b for b in body if b)
    text = re.sub(r"\s+", " ", text).strip()
    return text, flags


def norm(s: str) -> str:
    return re.sub(r"\W+", "", s.casefold())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    rows = []
    for p in a.inputs:
        for r in map(json.loads, p.open()):
            text, flags = extract(r["raw_output"])
            if not text:
                flags.append("empty")
            else:
                if norm(text) == norm(r["original"]):
                    flags.append("copy_of_original")
                lang, _ = langid.classify(text)
                if lang != r["language"]:
                    flags.append(f"wrong_language:{lang}")
            if text and INLINE_NOTE.search(text):
                flags.append("inline_note")
            if r.get("finish_reason") == "length":
                flags.append("truncated")
            size = len if r["language"] in ("zh", "ja") else (lambda t: len(t.split()))  # CJK: characters
            n_orig, n_simp = size(r["original"]), size(text)
            if n_simp > 2.5 * n_orig + 20:
                flags.append("much_longer_than_original")
            fatal = {"empty", "copy_of_original", "multiple_versions", "truncated", "inline_note"} | {f for f in flags if f.startswith("wrong_language")}
            r.update(simplification=text, format_flags=flags,
                     format_ok=not (set(flags) & fatal), length_ratio=round(n_simp / max(n_orig, 1), 2))
            rows.append(r)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    by = Counter((r["generator"], r["format_ok"]) for r in rows)
    for g in sorted({r["generator"] for r in rows}):
        print(g, "format_ok", by[(g, True)], "/", by[(g, True)] + by[(g, False)],
              dict(Counter(f.split(":")[0] for r in rows if r["generator"] == g for f in r["format_flags"])))


if __name__ == "__main__":
    main()
