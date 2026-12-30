"""CSV sheets for human review (ranking): 10 originals per language x 3 audiences x all generators.

One CSV per language (UTF-8 with BOM so Excel opens it correctly). Systems are shown with short
names (not blind, decided 26 Nov 2026), in random order within every (original, audience) block;
reviewers rank the 8 outputs of each block from 1 (best) to 8 (worst).
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from .postprocess import extract

AUDIENCE_LABEL = {"iq70": "IQ 70 (intellectual disability)", "b1": "B1 learner (CEFR)", "child": "Child 9-12"}
SHORT_NAME = {"openai": "gpt", "gemini": "gemini", "deepseek": "deepseek", "qwen35_27b": "qwen27",
              "gemma4_12b": "gemma4-12", "gemma4_31b": "gemma4-31", "gemma3_12b": "gemma3-12", "gemma3_27b": "gemma3-27"}
SCORES = ["rank"]
INSTRUCTIONS = """HOW TO REVIEW: RANKING
Each block = one original + one audience (8 rows, one per system, in random order).
In column 'rank', order the 8 simplifications of the block from best (1) to worst (8).
Use each number once per block; ties are allowed only if two outputs are identical.
"Best" = the one you would most like to use as a simplification of this original for this audience:
keeps the important information, adds nothing false, is clearly easier to read, is grammatical and
natural in this language, and is suitable for the audience.
comment: optional, e.g. why the best/worst one (lost a key fact, wrong language, too hard, unsuitable)."""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--gen-dir", default="generations", help="subdirectory of run-dir with *.jsonl generations")
    ap.add_argument("--out-dir", default="human_review")
    ap.add_argument("--per-language", type=int, default=10)
    ap.add_argument("--items", default="", help="comma-separated item-number suffixes to use instead of the first N (e.g. 001,026)")
    ap.add_argument("--seed", type=int, default=20261126)
    a = ap.parse_args()
    gens = sorted((a.run_dir / a.gen_dir).glob("*.jsonl"))
    out_dir = a.run_dir / a.out_dir
    out_dir.mkdir(exist_ok=True)
    blocks: dict[tuple, list[dict]] = defaultdict(list)
    originals = {}
    for p in gens:
        for r in map(json.loads, p.open()):
            suffix = r["item_id"].split("-")[1]
            if (suffix not in a.items.split(",")) if a.items else int(suffix) >= a.per_language:
                continue
            text, flags = extract(r["raw_output"])
            blocks[(r["language"], r["item_id"], r["audience"])].append(
                {"generator": r["generator"], "model": r["model"], "text": text or "(empty output)"})
            originals[r["item_id"]] = r["original"]
    generators = sorted({g["generator"] for b in blocks.values() for g in b})
    sources = {}  # where each original comes from: curated corpus, or web host
    if (a.run_dir / "originals.jsonl").exists():
        for o in map(json.loads, (a.run_dir / "originals.jsonl").open()):
            if o.get("source_type") == "web":
                url = o.get("source_url", "")
                sources[o["item_id"]] = "OpenWebText" if url.startswith("openwebtext:") else f"web: {o.get('source_host', '')}"
            else:
                sources[o["item_id"]] = o.get("source_corpus", "")
    rng = random.Random(a.seed)
    key_rows, summary = [], defaultdict(int)
    letters = "ABCDEFGHIJKL"
    for lang in sorted({k[0] for k in blocks}):
        path = out_dir / f"human_review_{lang}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["row_id", "item_id", "audience", "original", "source", "system", "simplification", *SCORES, "comment"])
            for (l, item, aud) in sorted(k for k in blocks if k[0] == lang):
                b = blocks[(l, item, aud)][:]
                rng.shuffle(b)
                for letter, g in zip(letters, b):
                    row_id = f"{item}:{aud}:{SHORT_NAME.get(g['generator'], g['generator'])}"
                    w.writerow([row_id, item, AUDIENCE_LABEL[aud], originals[item], sources.get(item, ""), SHORT_NAME.get(g["generator"], g["generator"]), g["text"], *[""] * len(SCORES), ""])
                    key_rows.append([row_id, g["generator"], g["model"]])
                    summary[lang] += 1
    with (out_dir / "systems.csv").open("w", encoding="utf-8", newline="") as f:  # short name -> exact model id
        names = {r[1]: r[2] for r in key_rows}
        csv.writer(f).writerows([["system", "generator", "model"], *[[SHORT_NAME.get(g, g), g, m] for g, m in sorted(names.items())]])
    (out_dir / "INSTRUCTIONS.txt").write_text(INSTRUCTIONS + "\n", encoding="utf-8")
    print("generators:", generators)
    print("rows per language:", dict(summary))


if __name__ == "__main__":
    main()
