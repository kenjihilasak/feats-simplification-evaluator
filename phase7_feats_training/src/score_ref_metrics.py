"""Reference-free and reference-based scores on the annotators' rankings (English).

Reference = the annotator's ideal simplification, used only where it is not a copy of one of the versions
(otherwise the copied version would win by identity). Writes one jsonl row per (case, version) with:
  bertscore_free  BERTScore F1 of the version against the original (roberta-large, the English default)
  bertscore_ref   BERTScore F1 against the reference                 (only cases with a usable reference)
  lens_ref        LENS (reference-based)                              (idem)
and the case list with a usable reference.
"""
import argparse, json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--items", type=Path, required=True); p.add_argument("--export", type=Path, required=True)
    p.add_argument("--language", default="EN"); p.add_argument("--output", type=Path, required=True)
    p.add_argument("--case-list", type=Path, required=True)
    p.add_argument("--lens-salsa", required=True); p.add_argument("--lens", required=True)
    a = p.parse_args()
    items = {r["case_id"]: r for r in map(json.loads, open(a.items)) if r["case_id"].startswith(a.language + "-")}
    ideal = {}
    for r in map(json.loads, open(a.export)):
        h = r.get("human_final") or {}
        t = (h.get("ideal_simplification") or "").strip()
        if r["case_id"] in items and t and t not in [v.strip() for v in items[r["case_id"]]["versions"].values()]:
            ideal[r["case_id"]] = t
    rows = [{"evaluation_id": f"{c}|{v}", "case_id": c, "original": it["original"], "simple": t}
            for c, it in items.items() for v, t in sorted(it["versions"].items())]
    ref_rows = [r for r in rows if r["case_id"] in ideal]

    from bert_score import score as bscore
    _, _, f = bscore([r["simple"] for r in rows], [r["original"] for r in rows], lang="en", batch_size=32)
    for r, v in zip(rows, f.tolist()):
        r["bertscore_free"] = v
    _, _, f = bscore([r["simple"] for r in ref_rows], [ideal[r["case_id"]] for r in ref_rows], lang="en", batch_size=32)
    for r, v in zip(ref_rows, f.tolist()):
        r["bertscore_ref"] = v

    from lens import LENS, download_model
    comp, simp, refs = [r["original"] for r in ref_rows], [r["simple"] for r in ref_rows], [[ideal[r["case_id"]]] for r in ref_rows]
    # LENS-SALSA's released model only takes the reference-free input (its reference branch fails on
    # missing edit tags), so only LENS is scored with references.
    lens = LENS(download_model(a.lens), rescale=True)
    for r, v in zip(ref_rows, lens.score(comp, simp, refs, batch_size=8, devices=[0])):
        r["lens_ref"] = float(v)

    a.output.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    a.case_list.write_text("\n".join(sorted(ideal)) + "\n")
    print("cases", len(items), "with reference", len(ideal), "rows", len(rows))


if __name__ == "__main__":
    main()
