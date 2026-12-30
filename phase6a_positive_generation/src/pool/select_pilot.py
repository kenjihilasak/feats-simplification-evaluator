"""Stratified candidate sample for a generator pilot from the filtered pools.

Per language: half curated (spread evenly over the curated corpora present), half web (spread over
site types guessed from the host: news, blog, edu_gov, commerce, forum, other; OpenWebText is its own type).
At most one sentence per web host, and no stratum (curated corpus or site type) above
--max-source-share of the language quota unless nothing else is left (reported). Writes N candidates per language for manual review.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
from pathlib import Path

SITE_TYPES = [
    ("news", r"news|xinhua|sina|sohu|udn\.|chinanews|people\.com|ifeng|aljazeera|alarabiya|youm7|alwafd|ahram|reuters|bbc|noticia|notizi|novost|новост|diario|periodico|giornale|gazet|газет|press|tribun|times|post|herald|"
             r"journal|cronica|corriere|repubblica|stampa|tass|ria|rbc|lenta|kommersant|izvestia|vedomosti|elpais|elmundo|abc\."),
    ("blog", r"blog|douban|zhihu|wordpress|livejournal|medium|tumblr|diary|dnevnik|substack"),
    ("edu_gov", r"\.edu|\.gov|\.gob|\.ac\.|univ|uni-|unive|cole?gio|scuola|школ|universidad|ministerio|ministero|"
                r"министерств|comune\.|ayuntamiento|junta|region|regione|\.mil"),
    ("commerce", r"tripadvisor|hotels\.com|haraj|taobao|jd\.com|shop|store|tienda|negozio|магазин|market|outlet|hotel|travel|viaj|booking|inmobili|immobil|"
                 r"недвиж|auto|motor|precio|prezzo|цена"),
    ("forum", r"forum|bbs|tieba|vb\.|montada|منتدى|foro|board|community|comunidad|форум"),
]


def site_type(row: dict) -> str:
    if row.get("source_type") != "web":
        return row["source_corpus"]
    if row.get("source_url", "").startswith("openwebtext:"):
        return "openwebtext"
    host = row.get("source_host", "").lower()
    for name, pat in SITE_TYPES:
        if re.search(pat, host):
            return name
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool-dir", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--per-language", type=int, default=100, help="candidates to draw (review keeps half)")
    ap.add_argument("--web-share", type=float, default=0.5)
    ap.add_argument("--languages", default="en,es,it,ru")
    ap.add_argument("--max-source-share", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=20261127)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    out = []
    for lang in a.languages.split(","):
        rows = [json.loads(l) for l in (a.pool_dir / f"{lang}.jsonl").open()]
        groups: dict[str, list[dict]] = collections.defaultdict(list)
        for r in rows:
            r["stratum"] = site_type(r)
            groups[("web" if r["source_type"] == "web" else "curated", r["stratum"])].append(r)
        for g in groups.values():
            rng.shuffle(g)
        n_web = round(a.per_language * a.web_share) if any(k[0] == "web" for k in groups) else 0
        if not any(k[0] == "curated" for k in groups):
            n_web = a.per_language
        quota = {"web": n_web, "curated": a.per_language - n_web}
        chosen, hosts = [], set()
        cap = max(1, int(a.max_source_share * a.per_language + 0.5))
        per_stratum: collections.Counter = collections.Counter()
        over_cap = 0
        for kind in ["curated", "web"]:
            keys = sorted(k for k in groups if k[0] == kind)
            taken = 0
            for capped in (True, False):  # second pass only if the cap leaves the quota unfilled
                while taken < quota[kind]:
                    progress = False
                    for k in keys:
                        if capped and k[1] != "openwebtext" and per_stratum[k] >= cap:
                            continue
                        while groups[k] and taken < quota[kind]:
                            r = groups[k].pop()
                            h = r.get("source_host") or r.get("source_url", "").rsplit(":", 1)[0]
                            if kind == "web" and h in hosts and not h.startswith("openwebtext"):
                                continue
                            hosts.add(h); chosen.append(r); taken += 1; per_stratum[k] += 1
                            over_cap += not capped
                            progress = True
                            break
                    if not progress:
                        break
        for i, r in enumerate(chosen):
            out.append({"candidate_id": f"{lang}-c{i:03d}", **r})
        print(lang, len(chosen), dict(collections.Counter(r["stratum"] for r in chosen)), "over_cap:", over_cap)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
