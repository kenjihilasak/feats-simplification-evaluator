"""Build a filtered pool of candidate originals per language from Phase 2b corpora + sampled web text.

Filters (each rejection is counted by reason):
  length      20-40 words (configurable); Chinese: 50-100 characters (len of the UTF-8 string)
  form        must start with an uppercase letter and end with . ! ? (or closing quote)
  web_junk    URLs, e-mails, phone numbers, HTML entities, '...' truncation, boilerplate phrases
              (cookies, privacy, terms, contact forms, menus), too many digits/symbols, ALL CAPS
  glue        headline glued to a sentence: >=2 capitalised words mid-sentence that are not part of a
              named entity (spaCy)
  ne_density  >=20% of words inside named entities, or >=5 entities (lists of names/places).
              spaCy for en/es/it/ru/fr/ca/zh (zh: zh_core_web_trf on GPU if --spacy-gpu, else sm);
              Arabic has no spaCy pipeline -> Davlan/xlm-roberta-base-ner-hrl + digits.
  web hosts   dictionaries / word lists (thefreedictionary, wiktionary, dic.academic...) are dropped
  language    langid disagrees with the expected language
  dedupe      duplicates and the frozen evaluation set (strong key)
  unbalanced  an opening quote or bracket without its closing pair, or the reverse (v1 filter)
Sentence splitting also cuts at '.Capital' with no space ('motion.Felix'), and does not cut after
abbreviations such as 'Mr.' or 'Dr.'.
Difficulty is marked, not filtered: English rows get `fkgl` (Flesch-Kincaid grade); the classifier
mark is added later by mark_difficulty.py.
Excluded corpora: Wikipedia-Vikidia (loose alignment). Originals of generator_pilot_v1 are excluded too.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path("/scratch/pjbd103/feats-simplification-evaluator")
sys.path.insert(0, str(ROOT / "phase6a_positive_generation/runs/audience_multilingual_smoke/deps"))
import langid  # noqa: E402

SPACY = {"en": "en_core_web_sm", "es": "es_core_news_sm", "it": "it_core_news_sm", "ru": "ru_core_news_sm",
         "fr": "fr_core_news_sm", "ca": "ca_core_news_sm", "zh": "zh_core_web_sm", "ar": None}
ZH_TRF = "zh_core_web_trf"
AR_NER = "Davlan/xlm-roberta-base-ner-hrl"
CJK = {"zh"}
UNCASED = {"zh", "ar"}
BAD_HOST = re.compile(r"dictionar|wiktionary|dic\.academic|slovar|словар|gramota|translate|lexilogos", re.I)
RESERVED = ROOT / "phase6_degraded_corpus/runs/evaluation_originals_v3/reserved_original_membership.jsonl"
PILOT_V1 = ROOT / "phase6a_positive_generation/runs/generator_pilot_v1/originals.jsonl"
# originals already used for the training corpus v1 (positives were generated for them)
USED_TC1 = sorted((ROOT / "phase6_degraded_corpus/runs/training_corpus_v1/pools/en").glob("milestone_*.jsonl"))
EXCLUDED_CORPORA = {"Wikipedia-Vikidia"}  # overridable with --allow-corpus

SPLIT = re.compile(r"(?<=[.!?…])[\"”»]?\s+(?=[\"“«¿¡]?[A-ZÁÉÍÓÚÑÀÈÌÒÙÜÇА-ЯЁ])")
SPLIT_AR = re.compile(r"(?<=[.!?؟])\s+")
SPLIT_ZH = re.compile(r"(?<=[。！？])[”」』]?")  # Chinese full stop U+3002 and full-width ！？; no spaces
END_OK = re.compile(r"[.!?][\"”»)]?$")
END_OK_AR = re.compile(r"[.!؟][\"”»)]?$")
END_OK_ZH = re.compile(r"[。！？][”」』]?$")
JUNK_ANY = re.compile(  # never valid in a clean original, any source
    r"https?://|www\.|\S+@\S+\.\w|\b\d{2,4}[-. ]\d{3}[-. ]\d{2,4}\b|&\w+;|\.\.\.|…|\||\[|\]| » |>>")
JUNK_WEB = re.compile(  # page furniture; only applied to web text (in Wikipedia these words are content)
    r"\b(cookies?|privacidad|privacy( policy)?|t[ée]rminos y condiciones|terms (of use|and conditions)|aviso legal|"
    r"condizioni d'uso|informativa( sulla privacy)?|protezione dei dati|политик[аи] конфиденциальности|"
    r"персональн\w+ данн\w+|haz clic|click here|clicca|нажмите|suscr[ií]be\w*|subscribe|iscriviti|подпиш\w+|"
    r"newsletter|inicia sesi[oó]n|log ?in|accedi|войти|регистрац\w+|comentarios|commenti|комментари\w*|"
    r"leer m[aá]s|read more|leggi (di )?pi[uù]|подробнее|copyright|todos los derechos|all rights reserved|"
    r"tutti i diritti|все права|a[ñn]adir al carrito|add to cart|aggiungi al carrello|в корзину|env[ií]o gratis|"
    r"spedizione gratuita)\b|©",
    re.I)
WORD = re.compile(r"[^\W\d_]+", re.U)


def detokenize(text: str) -> str:
    """Undo corpus tokenisation (PaCCSS-IT, WikiLarge...): 'parola , altra .' -> 'parola, altra.'"""
    t = re.sub(r"\s+([,.;:!?%)\]»”])", r"\1", text)
    t = re.sub(r"([(\[«“¿¡])\s+", r"\1", t)
    t = re.sub(r"(\b\w+['’])\s+(?=\w)", r"\1", t)  # l' accantonamento -> l'accantonamento
    t = re.sub(r"\s+(n't|'s|'re|'ve|'ll|'d|'m)\b", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def strong_key(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.casefold())


GLUED = re.compile(r"(?<=[a-zà-ÿа-яё][.!?])(?=[\"“«]?[A-ZÁÉÍÓÚÑÀÈÌÒÙÜÇА-ЯЁ][a-zà-ÿа-яё])")  # 'motion.Felix'
ABBREV = re.compile(  # a piece ending in one of these did not end a sentence: glue it to the next piece
    r"(?:^|\s)(?:Mr|Mrs|Ms|Dr|Prof|Sr|Sra|Srta|Jr|St|Mt|Gen|Col|Lt|Capt|Sgt|Gov|Sen|Rep|Rev|Hon|Pres|"
    r"Dott|Sig|Avv|Ing|Arch|Mme|Mlle|Mgr|Fr|No|Nr|Vol|vs|etc|approx|ca|cf|Inc|Ltd|Co|Corp|Jan|Feb|Mar|Apr|"
    r"Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|U\.S|U\.K|г|ул|им|т\.е|т\.к|др|проф)\.$")


def split_sentences(text: str, lang: str) -> list[str]:
    if lang in CJK:
        return [m.strip() for m in re.findall(r"[^。！？]+[。！？][”」』]?", text)]
    if lang == "ar":
        return SPLIT_AR.split(text)
    pieces = [p for chunk in SPLIT.split(text) for p in GLUED.split(chunk)]
    merged: list[str] = []
    for p in pieces:
        if merged and ABBREV.search(merged[-1]):
            merged[-1] = f"{merged[-1]} {p}"
        else:
            merged.append(p)
    return merged


QUOTE_PAIRS = {"“": "”", "«": "»", "「": "」", "『": "』", "(": ")", "[": "]", "{": "}", "（": "）"}


def balanced(s: str) -> bool:
    """True when every opening quote/bracket is closed in order; straight double quotes must be even."""
    if s.count('"') % 2:
        return False
    closers = set(QUOTE_PAIRS.values())
    stack: list[str] = []
    for ch in s:
        if ch in QUOTE_PAIRS:
            stack.append(QUOTE_PAIRS[ch])
        elif ch in closers:
            if not stack or stack.pop() != ch:
                return False
    return not stack


def syllables(word: str) -> int:
    w = word.lower()
    groups = len(re.findall(r"[aeiouy]+", w))
    return max(1, groups - (1 if w.endswith("e") and not w.endswith(("le", "ye")) and groups > 1 else 0))


def fkgl(s: str) -> float:
    """Flesch-Kincaid grade of one English sentence (same fallback formula as training corpus v1)."""
    words = re.findall(r"[A-Za-z']+", s)
    if not words:
        return 0.0
    return round(0.39 * len(words) + 11.8 * sum(map(syllables, words)) / len(words) - 15.59, 2)


def cheap_reject(s: str, lang: str, lo: int, hi: int, web: bool, zh_lo: int, zh_hi: int) -> str | None:
    if lang in CJK:
        if not zh_lo <= len(s) <= zh_hi:
            return "length"
        if not END_OK_ZH.search(s):
            return "form"
    else:
        words = s.split()
        if not lo <= len(words) <= hi:
            return "length"
        end = END_OK_AR if lang == "ar" else END_OK
        starts_ok = lang in UNCASED or s[0].isupper() or s[0] in "\"“«¿¡"
        if not starts_ok or not end.search(s):
            return "form"
    if JUNK_ANY.search(s) or (web and JUNK_WEB.search(s)):
        return "web_junk"
    if not balanced(s):
        return "unbalanced"
    chars = s.replace(" ", "")
    letters = sum(c.isalpha() for c in chars)
    min_letters = 0.75 if lang in CJK else 0.80  # CJK punctuation is denser
    if letters / len(chars) < min_letters or sum(c.isdigit() for c in chars) / len(chars) > 0.15:
        return "web_junk"
    if lang not in UNCASED and sum(c.isupper() for c in chars) / max(letters, 1) > 0.25:
        return "web_junk"
    if lang not in CJK:
        words = s.split()
        if web and len(set(w.casefold() for w in words)) < 0.5 * len(words):
            return "web_junk"
    if lang == "zh" and re.search(r"[A-Za-z]{4,}.*[A-Za-z]{4,}", s):
        return "web_junk"  # mixed-script advertising / product names
    return None


def candidates(lang: str, web_docs: Path | None, allow: set[str]):
    p = ROOT / f"phase2b_consolidation/data/{lang}/feats_consolidated.jsonl"
    for line in (p.open() if p.exists() else []):
        r = json.loads(line)
        corpus = r["corpora"][0]["corpus"]
        if corpus in EXCLUDED_CORPORA - allow:
            continue
        yield {"canonical_original_id": r["canonical_original_id"], "language": lang, "original": detokenize(r["original"]),
               "source_corpus": corpus, "source_type": "curated"}
    if web_docs and web_docs.exists():
        for line in web_docs.open():
            d = json.loads(line)
            host = d["url"].split("/")[2] if d["url"].count("/") >= 2 else d["url"]
            if BAD_HOST.search(host):
                yield {"_drop": "bad_host"}
                continue
            for k, s in enumerate(split_sentences(d["text"], lang)):
                s = re.sub(r"\s+", "" if lang in CJK else " ", s).strip()
                if s:
                    yield {"canonical_original_id": f"original:{lang}:web:{d['doc_id']}:{k}", "language": lang,
                           "original": s, "source_corpus": "web", "source_type": "web", "source_url": d["url"],
                           "source_host": host, "sentence_index": k}


class ArabicNER:
    """Duck-typed stand-in for spaCy: returns (ne_share, n_entities, mid_caps=0) per sentence."""

    def __init__(self):
        import torch
        from transformers import pipeline
        self.p = pipeline("token-classification", model=AR_NER, aggregation_strategy="simple",
                          device=0 if torch.cuda.is_available() else -1)

    def score(self, texts):
        for t, ents in zip(texts, self.p(list(texts), batch_size=64)):
            words = re.findall(r"\w+", t)
            covered = sum(len(re.findall(r"\w+", e["word"])) for e in ents)
            covered += sum(1 for w in words if re.fullmatch(r"[\d٠-٩]+", w))  # numbers count as entities
            yield covered / max(len(words), 1), len(ents), 0


def spacy_scores(nlp, texts, lang, n_process):
    for doc in nlp.pipe(texts, batch_size=256, n_process=n_process):
        if lang in CJK:
            toks = [t for t in doc if not t.is_punct and not t.is_space]
            share = sum(len(t.text) for t in toks if t.ent_type_) / max(sum(len(t.text) for t in toks), 1)
            yield share, len(doc.ents), 0
            continue
        words = [t for t in doc if t.is_alpha]
        share = sum(bool(t.ent_type_) for t in words) / max(len(words), 1)
        mid_caps = sum(1 for t in doc[1:] if t.is_alpha and t.text[0].isupper() and not t.ent_type_
                       and not doc[t.i - 1].is_sent_start and doc[t.i - 1].text not in ".!?:;\"“«(-—–")
        yield share, len(doc.ents), mid_caps


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--language", required=True, choices=list(SPACY))
    ap.add_argument("--web-docs", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--min-words", type=int, default=20)
    ap.add_argument("--max-words", type=int, default=40)
    ap.add_argument("--zh-min-chars", type=int, default=50)
    ap.add_argument("--zh-max-chars", type=int, default=100)
    ap.add_argument("--ne-share", type=float, default=0.20)
    ap.add_argument("--max-entities", type=int, default=5)
    ap.add_argument("--n-process", type=int, default=8)
    ap.add_argument("--spacy-gpu", action="store_true", help="use zh_core_web_trf on GPU for Chinese")
    ap.add_argument("--allow-corpus", action="append", default=[], help="re-admit an excluded corpus (e.g. Wikipedia-Vikidia)")
    ap.add_argument("--max-candidates", type=int, default=0, help="stop NER after this many survivors (0 = all)")
    a = ap.parse_args()

    lang = a.language
    langid.set_languages(["en", "es", "it", "ru", "fr", "pt", "de", "ca", "uk", "be", "zh", "ja", "ar", "fa", "ur"])
    reserved = {json.loads(l)["strong_key"] for l in RESERVED.open()}
    pilot = {strong_key(json.loads(l)["original"]) for l in PILOT_V1.open()}
    pilot |= {strong_key(json.loads(l)["original"]) for p in USED_TC1 for l in p.open()}
    seen: set[str] = set()
    stats: collections.Counter = collections.Counter()
    survivors = []
    for c in candidates(lang, a.web_docs, set(a.allow_corpus)):
        if "_drop" in c:
            stats[f"{c['_drop']}:web"] += 1
            continue
        stats[f"in:{c['source_type']}"] += 1
        key = strong_key(c["original"])
        if key in seen or key in reserved or key in pilot:
            stats[f"dedupe:{c['source_type']}"] += 1
            continue
        seen.add(key)
        why = cheap_reject(c["original"], lang, a.min_words, a.max_words, c["source_type"] == "web",
                           a.zh_min_chars, a.zh_max_chars)
        if why:
            stats[f"{why}:{c['source_type']}"] += 1
            continue
        if langid.classify(c["original"])[0] != lang:
            stats[f"language:{c['source_type']}"] += 1
            continue
        survivors.append(c)
    if a.max_candidates and len(survivors) > a.max_candidates:
        import random
        random.Random(20261203).shuffle(survivors)
        stats["subsampled_before_ner"] = len(survivors) - a.max_candidates
        survivors = survivors[: a.max_candidates]
    texts = [c["original"] for c in survivors]
    if lang == "ar":
        scores = ArabicNER().score(texts)
    else:
        import spacy
        name = SPACY[lang]
        if lang == "zh" and a.spacy_gpu:
            spacy.require_gpu()
            name = ZH_TRF
        nlp = spacy.load(name, disable=["lemmatizer"])
        scores = spacy_scores(nlp, texts, lang, 1 if a.spacy_gpu else a.n_process)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as out:
        for c, (ne_share, n_ents, mid_caps) in zip(survivors, scores):
            if ne_share >= a.ne_share or n_ents >= a.max_entities:
                stats[f"ne_density:{c['source_type']}"] += 1
                continue
            if c["source_type"] == "web" and lang not in UNCASED and mid_caps >= 2:
                stats["glue:web"] += 1
                continue
            n_units = len(c["original"]) if lang in CJK else len(c["original"].split())
            c.update(ne_share=round(ne_share, 3), n_entities=n_ents, n_words=n_units)
            if lang == "en":
                c["fkgl"] = fkgl(c["original"])
            out.write(json.dumps(c, ensure_ascii=False) + "\n")
            stats[f"kept:{c['source_type']}"] += 1
    report = {"language": lang, "params": {k: v for k, v in vars(a).items() if k not in ("output", "web_docs")},
              "counts": dict(sorted(stats.items()))}
    a.output.with_suffix(".report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
