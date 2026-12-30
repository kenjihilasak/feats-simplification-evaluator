"""Prepare aligned Phase 5 inputs and human targets for the paper benchmarks."""

import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def tokens(text):
    return frozenset(re.findall(r"\w+", text.casefold()))


def overlaps(training_paths, originals):
    candidates = {tokens(text): text for text in originals}
    index = defaultdict(set)
    for candidate in candidates:
        for token in candidate:
            index[token].add(candidate)
    excluded = set()
    seen = set()
    for path in training_paths:
        with path.open() as handle:
            for line in handle:
                source = tokens(json.loads(line)["original"])
                if not source or source in seen:
                    continue
                seen.add(source)
                for token in source:
                    for candidate in index.get(token, ()):
                        if candidate not in excluded and len(source & candidate) >= 0.8 * len(source | candidate):
                            excluded.add(candidate)
    return excluded


def collect(args):
    for dataset, path, columns in (
        ("simplicity_da", args.simplicity_da, {"meaning": "meaning_zscore", "fluency": "fluency_zscore",
                                             "simplicity": "simplicity_zscore"}),
        ("structural_simplicity", args.structural, {key: key for key in
            ("meaning", "grammaticality", "simplicity", "structural_simplicity")}),
    ):
        for i, row in enumerate(csv_rows(path)):
            yield dataset, str(i), row["orig_sent"], row["simp_sent"], {
                key: float(row[column]) for key, column in columns.items()
            }

    ratings = defaultdict(lambda: defaultdict(list))
    for row in csv_rows(args.human_likert):
        key = (row["sentence_id"], row["system_name"], row["source"], row["simplification"])
        ratings[key][row["aspect"].strip().casefold()].append(float(row["rating"]))
    for i, ((_, _, source, candidate), aspects) in enumerate(ratings.items()):
        yield "human_likert", str(i), source, candidate, {
            key: sum(values) / len(values) for key, values in aspects.items()
        }

    for path in args.med:
        for i, row in enumerate(csv_rows(path)):
            source, candidate = row["Expert"], row["Simple"]
            if source.strip() == candidate.strip():
                continue
            group = f"{path.stem}:{i}"
            yield "med_easi", f"{group}:forward", source, candidate, {"direction": 1}
            yield "med_easi", f"{group}:reverse", candidate, source, {"direction": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("simplicity-da", "human-likert", "structural", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--med", nargs="+", type=Path, required=True)
    parser.add_argument("--training", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    rows = list(collect(args))
    excluded = overlaps(args.training, {source for _, _, source, _, _ in rows})
    medical_exclusions = {key.rsplit(":", 1)[0] for dataset, key, source, _, _ in rows
                          if dataset == "med_easi" and tokens(source) in excluded}
    with args.output.open("x", encoding="utf-8") as handle:
        for dataset, key, source, candidate, targets in rows:
            group = hashlib.sha256(source.encode()).hexdigest()
            if dataset == "med_easi":
                group = key.rsplit(":", 1)[0]
            row = dict(canonical_pair_id=f"{dataset}:{key}", language="en", original=source, simple=candidate,
                       dataset=dataset, group=group, targets=targets,
                       training_overlap=tokens(source) in excluded or group in medical_exclusions)
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
