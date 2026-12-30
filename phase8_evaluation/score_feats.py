"""Score the frozen FEATS human-stage checkpoint on aligned benchmark inputs."""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input", "output", "checkpoint", "training-src", "cache-dir"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    sys.path.insert(0, str(args.training_src))
    from human_stage_common import load_human_model, predict

    with args.input.open() as handle:
        rows = [json.loads(line) for line in handle]
    checkpoint = args.checkpoint
    parts = list(load_human_model(str(checkpoint), checkpoint / "model.json", args.cache_dir, trainable=False))
    parts[3] = parts[3].to("cuda")
    parts[4] = parts[4].to("cuda")
    output = {row["canonical_pair_id"]: {} for row in rows}
    for axis in ("OVERALL", "MEANING", "FLUENCY"):
        selected = [row for row in rows if not row["training_overlap"] and (
            axis == "OVERALL" or (axis == "MEANING" and "meaning" in row["targets"])
            or (axis == "FLUENCY" and {"fluency", "grammaticality"} & row["targets"].keys())
        )]
        items = [dict(original=row["original"], candidate=row["simple"], axis=axis) for row in selected]
        for row, score in zip(selected, predict(parts, items, args.batch_size), strict=True):
            output[row["canonical_pair_id"]][axis] = score
        print(f"{axis}: {len(items)} predictions", flush=True)
    with args.output.open("x", encoding="utf-8") as handle:
        for key, scores in output.items():
            handle.write(json.dumps(dict(canonical_pair_id=key, **scores)) + "\n")


if __name__ == "__main__":
    main()
