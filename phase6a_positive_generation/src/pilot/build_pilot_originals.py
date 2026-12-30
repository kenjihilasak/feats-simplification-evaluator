"""Select 100 originals per language for the generator pilot (Gemma/Qwen/DeepSeek/Gemini/GPT).

Keeps the 10 originals of the earlier audience smoke test, then fills up to N per language
with a corpus-stratified random sample from the Phase 2b consolidated data.
Excludes Wikipedia-Vikidia (loose alignment) and the frozen evaluation set.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path("/scratch/pjbd103/feats-simplification-evaluator")
CONSOLIDATED = ROOT / "phase2b_consolidation/data/{lang}/feats_consolidated.jsonl"
SMOKE = ROOT / "phase6a_positive_generation/runs/audience_multilingual_smoke/originals.jsonl"
RESERVED = ROOT / "phase6_degraded_corpus/runs/evaluation_originals_v3/reserved_original_membership.jsonl"
EXCLUDED_CORPORA = {"Wikipedia-Vikidia"}
WEB = Path("/scratch/pjbd103/source-corpora/{lang}-8.ol.xz")
WEB_DOCS = 30000  # read only the head of the web dump; enough for a pilot sample
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«\"])")


def web_sentences(lang: str):
    """Yield (url, sentence) from the first WEB_DOCS documents of the web dump (url<TAB>text per line)."""
    import lzma
    with lzma.open(str(WEB).format(lang=lang), "rt", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i >= WEB_DOCS:
                return
            url, _, text = line.rstrip("\n").partition("\t")
            for sent in SENT_SPLIT.split(text):
                yield url, sent.strip()


def web_usable(text: str, lang: str) -> bool:
    if not usable(text, lang) or not text[0].isupper():
        return False
    letters = sum(ch.isalpha() for ch in text)
    if letters / len(text) < 0.75 or sum(ch.isupper() for ch in text) / max(letters, 1) > 0.15:
        return False
    return not re.search(r"\d{3}[-. ]\d{3}|copyright|cookies|haz clic|click|suscr|©|\.{3}|\?\?|!!", text, re.I)
BAD = re.compile(r"https?://|www\.|[{}<>|=_]{2}|^\s*[-*•\d]+[.)]\s|\t|@")


def strong_key(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.casefold())


def usable(text: str, lang: str) -> bool:
    words = len(text.split())
    if not 12 <= words <= 60 or BAD.search(text):
        return False
    if not text.rstrip()[-1:] in ".!?»\"”…":
        return False
    if lang == "ru" and not re.search(r"[а-яё]", text, re.I):
        return False
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--languages", nargs="+", default=["en", "es", "it", "ru"])
    ap.add_argument("--per-language", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20261126)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    reserved = {json.loads(l)["strong_key"] for l in RESERVED.open()}
    smoke = [json.loads(l) for l in SMOKE.open()]
    rng = random.Random(args.seed)
    out = []
    for lang in args.languages:
        chosen = [dict(r, in_smoke_test=True) for r in smoke if r["language"] == lang]
        seen = {r["canonical_original_id"] for r in chosen} | {strong_key(r["original"]) for r in chosen}
        by_corpus: dict[str, list[dict]] = defaultdict(list)
        for line in Path(str(CONSOLIDATED).format(lang=lang)).open():
            r = json.loads(line)
            corpus = r["corpora"][0]["corpus"]
            oid, text = r["canonical_original_id"], r["original"].strip()
            key = strong_key(text)
            if corpus in EXCLUDED_CORPORA or oid in seen or key in seen or key in reserved or not usable(text, lang):
                continue
            seen.update({oid, key})
            by_corpus[corpus].append({"canonical_original_id": oid, "language": lang, "original": text,
                                      "source_corpus": corpus, "in_smoke_test": False})
        if len(seen) // 2 + sum(map(len, by_corpus.values())) < args.per_language:  # too few curated originals
            web_seen = set()
            for url, text in web_sentences(lang):
                key = strong_key(text)
                host = url.split("/")[2] if url.count("/") >= 2 else url
                if key in seen or key in reserved or host in web_seen or not web_usable(text, lang):
                    continue
                web_seen.add(host)  # at most one sentence per site
                seen.add(key)
                oid = "original:%s:web:%s" % (lang, __import__("hashlib").sha256(text.encode()).hexdigest())
                by_corpus["web"].append({"canonical_original_id": oid, "language": lang, "original": text,
                                         "source_corpus": "web", "source_url": url, "in_smoke_test": False})
        for rows in by_corpus.values():
            rng.shuffle(rows)
        corpora = sorted(by_corpus)
        while len(chosen) < args.per_language and any(by_corpus.values()):
            for c in corpora:  # round-robin across corpora for domain diversity
                if by_corpus[c] and len(chosen) < args.per_language:
                    chosen.append(by_corpus[c].pop())
        print(lang, len(chosen), {c: sum(r["source_corpus"] == c for r in chosen) for c in corpora + ["(smoke)"]})
        out.extend(chosen)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        for i, r in enumerate(out):
            f.write(json.dumps({"item_id": f"{r['language']}-{i % args.per_language:03d}", **r}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
