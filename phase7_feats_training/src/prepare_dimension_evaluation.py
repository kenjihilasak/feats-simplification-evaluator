"""Build one input file with human per-axis judgements on real system outputs.

SALSA edit annotations are mapped to FEATS axes with fixed rules (chosen before any model was scored):
  SYN  same-meaning substitutions        OMIT deletions
  EXPL elaborations (+), repetition / irrelevance (-)
  SYNT structure changes and splits      MOD  reorderings
Each edit is worth +1..+3 (efficacy), 0 (no impact) or -1..-3 (severity). COMP and ILLOC have no SALSA counterpart.
MEANING: minus the severity of significant deletions, different information, factual errors, contradictions
and hallucinations. FLUENCY: minus the number of edits with a grammar error.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

SIZE = {"minor": 1, "somewhat": 2, "a lot": 3, "very": 3}
MEANING_INSERTIONS = {"factual", "contradiction", "hallucination"}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("||", " ")).strip()


def size(values: list, skipped: Counter) -> float | None:
    found = [SIZE[v] for v in values if v in SIZE]
    if not found:
        skipped["no_rating"] += 1
        return None
    return float(found[0])


def signed(quality: str, values: list, skipped: Counter) -> float | None:
    if quality in ("no", "trivial"):
        return 0.0
    value = size(values, skipped)
    if value is None:
        return None
    if quality in ("positive", "good"):
        return value
    if quality in ("negative", "bad"):
        return -value
    skipped["quality:" + str(quality)] += 1
    return None


def edits(annotations: dict, skipped: Counter):
    """Yield (axis, value) for strategy edits and the MEANING / FLUENCY penalties."""
    for kind, entries in annotations.items():
        for raw in entries.values():
            if not isinstance(raw, list) or not raw:
                skipped["empty"] += 1
                continue
            vals = [v[0] if isinstance(v, list) and v else v for v in raw]
            grammar = vals[-2] if kind == "reorder" and len(vals) > 1 else vals[-1]
            if grammar == "yes":
                yield "FLUENCY", -1.0
            if kind == "deletion":
                v = signed(vals[0], vals[1:2], skipped)
                if v is not None:
                    yield "OMIT", v
                    if v < 0:
                        yield "MEANING", v
            elif kind in ("insertion", "substitution"):
                head = vals[0]
                rest = vals[1:]
                if kind == "substitution":
                    if head == "same":
                        # [quality, efficacy, severity, grammar]
                        quality = rest[0]
                        pick = rest[2:3] if quality == "negative" else rest[1:2]
                        v = signed(quality, pick, skipped)
                        if v is not None:
                            yield "SYN", v
                        continue
                    if head == "less":
                        v = signed(rest[0], rest[1:2], skipped)
                        if v is not None and v < 0:
                            yield "MEANING", v
                        continue
                    if head == "different":
                        v = size(rest[:1], skipped)
                        if v is not None:
                            yield "MEANING", -v
                        continue
                    if head != "more":
                        skipped["substitution:" + str(head)] += 1
                        continue
                    head, rest = rest[0], rest[1:]
                if head == "elaboration":
                    v = size(rest, skipped)
                    if v is not None:
                        yield "EXPL", v
                elif head in ("repetition", "irrelevance"):
                    v = size(rest, skipped)
                    if v is not None:
                        yield "EXPL", -v
                elif head in MEANING_INSERTIONS:
                    v = size(rest, skipped)
                    if v is not None:
                        yield "MEANING", -v
            else:
                if kind == "structure":
                    vals = vals[1:]
                # [quality, severity, efficacy, grammar]
                pick = vals[1:2] if vals[0] == "negative" else vals[2:3]
                v = signed(vals[0], pick, skipped)
                if v is not None:
                    yield ("MOD" if kind == "reorder" else "SYNT"), v


AXES_SALSA = ("SYN", "OMIT", "EXPL", "SYNT", "MOD")


def salsa_rows(root: Path) -> tuple[list[dict], dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for name in ("train", "test"):
        for row in json.loads((root / f"data/salsa_{name}.json").read_text(encoding="utf-8")):
            groups[(clean(row["original"]), clean(row["simplified"]), row["system"])].append(row)
    skipped: Counter = Counter()
    result = []
    for number, ((original, candidate, system), anns) in enumerate(sorted(groups.items())):
        per = []
        for ann in anns:
            found = defaultdict(list)
            for axis, value in edits(ann["annotations"], skipped):
                found[axis].append(value)
            per.append(found)
        targets = {}
        for axis in AXES_SALSA:
            targets[axis] = {
                "net": float(np.mean([sum(p[axis]) for p in per])),
                "quality": float(np.mean([np.mean(p[axis]) for p in per if p[axis]])) if any(p[axis] for p in per) else None,
                "annotators_with_edit": sum(bool(p[axis]) for p in per),
                "per_annotator_net": [float(sum(p[axis])) for p in per]}
        for axis in ("MEANING", "FLUENCY"):
            targets[axis] = {"net": float(np.mean([sum(p[axis]) for p in per])),
                             "quality": None, "annotators_with_edit": sum(bool(p[axis]) for p in per),
                             "per_annotator_net": [float(sum(p[axis])) for p in per]}
        result.append({"evaluation_id": f"salsa:{number}", "dataset": "salsa", "original": original,
                       "candidate": candidate, "original_id": f"salsa:{original}", "system": system,
                       "annotators": len(anns), "targets": targets})
    return result, dict(skipped)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salsa", type=Path, required=True)
    p.add_argument("--eval-root", type=Path, required=True, help="phase7 runs folder with axis_validation_v1 and fluency_v2")
    p.add_argument("--lens-data", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    rows, skipped = salsa_rows(a.salsa)
    for name in ("simplicity_da", "human_likert"):
        merged: dict[tuple, dict] = {}
        for axis, folder in (("MEANING", "axis_validation_v1"), ("FLUENCY", "fluency_v2")):
            for line in (a.eval_root / folder / "data/evaluation" / f"{name}.jsonl").open(encoding="utf-8"):
                r = json.loads(line)
                row = merged.setdefault((r["original"], r["candidate"]), {
                    "evaluation_id": r["evaluation_id"], "dataset": name, "original": r["original"],
                    "candidate": r["candidate"], "original_id": r["original_id"], "system": r["system"], "targets": {}})
                row["targets"].setdefault(axis, {"net": float(r["human_score"]), "quality": None})
        rows += list(merged.values())
    for scale, fname in (("da", "simpDA_2022.csv"), ("likert", "simplikert_2022.csv")):
        g = defaultdict(list)
        for r in csv.DictReader((a.lens_data / fname).open(encoding="utf-8")):
            g[(r["Input.id"], r["Input.system"], r["Input.original"], r["Input.simplified"])].append(r)
        for (oid, system, original, candidate), rs in g.items():
            rows.append({"evaluation_id": f"simpeval22_{scale}:{oid}:{system}", "dataset": f"simpeval22_{scale}",
                         "original": original, "candidate": candidate, "original_id": f"simpeval22:{oid}", "system": system,
                         "targets": {ax: {"net": float(np.mean([float(r["Answer." + k]) for r in rs])), "quality": None}
                                     for ax, k in (("MEANING", "adequacy"), ("FLUENCY", "fluency"))}})
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as h:
        for r in rows:
            h.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(Counter(r["dataset"] for r in rows), skipped)
    s = [r for r in rows if r["dataset"] == "salsa"]
    print("annotators", Counter(r["annotators"] for r in s))
    for ax in AXES_SALSA + ("MEANING", "FLUENCY"):
        n1 = sum(r["targets"][ax]["annotators_with_edit"] > 0 for r in s)
        print(ax, "outputs with edit", n1, "by >=2 annotators", sum(r["targets"][ax]["annotators_with_edit"] > 1 for r in s))


if __name__ == "__main__":
    main()
