#!/usr/bin/env python3
"""Adapt training positives to the selected Phase 6 degradation recipes."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from phase6_degraded_corpus.src.common.contracts import read_jsonl, stable_key, write_jsonl

AXES = ("MEANING", "FLUENCY", "OMIT", "SYN", "EXPL", "MOD", "ILLOC")


def sample(rows: list[dict], seed: int, size: int) -> list[dict]:
    by_id: dict[str, dict[str, dict]] = {}
    for row in rows:
        if row["split"] == "train":
            by_id.setdefault(row["canonical_original_id"], {})[row["positive_source"]] = row
    eligible = [oid for oid, sources in by_id.items() if set(sources) == {"human", "gemini", "openai"}]
    picked = sorted(eligible, key=lambda oid: stable_key(seed, oid))[:size]
    return [by_id[oid][source] for oid in picked for source in ("human", "gemini", "openai")]


def prepare(positives: Path, run: Path, seed: int, size: int) -> dict:
    from phase6_degraded_corpus.src.common.languages import load_nlp
    from phase6_degraded_corpus.src.selection.select_fose_pools import eligible_rule_sites, structural_features
    from phase6_degraded_corpus.src.selection.select_multilingual_pools import illoc_host, mod_host, ILLOC_OPERATIONS
    nlp = load_nlp("en", disable=("ner",))
    chosen = sample(read_jsonl(positives), seed, size)
    base, structure = [], []
    for r in chosen:
        pair = {"canonical_pair_id": r["positive_id"], "positive_id": r["positive_id"],
                "canonical_original_id": r["canonical_original_id"], "corpus": r["positive_source"],
                "positive_source": r["positive_source"], "split": r["split"], "language": "en",
                "original": r["original"], "clean_simplification": r["simple"]}
        feats = structural_features(r["original"], r["simple"])
        sites = {a: eligible_rule_sites(a, feats, nlp, "en") for a in ("OMIT", "SYN", "EXPL")}
        sites = {a: s for a, s in sites.items() if s}
        mh, ih = mod_host(r["simple"], "en"), illoc_host(r["simple"], "en", nlp)
        base.append(pair)
        structure.append({**pair, "eligible_sites": sites, "mod_host": mh, "illoc_host": ih,
                          "selection_features": {k: feats[k] for k in ("overlap", "len_ratio", "edit_blocks")}})
    write_jsonl(run / "base_pairs.jsonl", base)
    write_jsonl(run / "structural.jsonl", structure)
    # LLM plans use the exact Phase 6 plan shapes.
    mod, illoc, contra = [], [], []
    for r in structure:
        if r["mod_host"]:
            h = r["mod_host"]
            idx = min(h["reorder"], key=lambda i: stable_key(seed, f'{r["positive_id"]}:{i}'))
            mod.append({**r, "target_axis": "MOD", "operation": "mod_front_heavy", "generator_kind": "llm",
                        "sentences": h["sentences"], "target_sentence_index": h["target_sentence_index"],
                        "reorder_index": idx, "rule_output": None, "plan_status": "ready"})
        if r["illoc_host"]:
            h = r["illoc_host"]
            illoc.append({**r, "target_axis": "ILLOC", "operation": ILLOC_OPERATIONS[h["kind"]],
                          "host_operation": ILLOC_OPERATIONS[h["kind"]], "generator_kind": "llm",
                          "sentences": h["sentences"], "target_sentence_index": h["target_sentence_index"],
                          "plan_status": "ready"})
        contra.append({**r, "target_axis": "CONTRA", "operation": "meaning_contradict", "generator_kind": "llm",
                       "plan_status": "ready"})
    write_jsonl(run / "plans/mod.jsonl", mod); write_jsonl(run / "plans/illoc.jsonl", illoc)
    write_jsonl(run / "plans/contra.jsonl", contra)
    (run / "checker_config.json").write_text(json.dumps(checker_config(), indent=2) + "\n")
    report = {"originals": len({r["canonical_original_id"] for r in base}), "positive_pairs": len(base),
              "by_source": dict(Counter(r["positive_source"] for r in base)),
              "eligibility": {a: dict(Counter(r["positive_source"] for r in structure if (r["eligible_sites"].get(a) if a in {"OMIT","SYN","EXPL"} else r[f'{a.lower()}_host']))) for a in ("OMIT","SYN","EXPL","MOD","ILLOC")}}
    (run / "prepare_report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def checker_config() -> dict:
    cfg = json.loads(Path("phase6_degraded_corpus/configs/experiments/mmi_en_v2_pools.json").read_text())
    cfg["cache_dir"] = "/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface"
    return cfg


def score_rules(run: Path, seed: int, device: str) -> dict:
    from phase6_degraded_corpus.src.evaluation.score_mmi_candidates import Checkers
    from phase6_degraded_corpus.src.evaluation.score_fose_candidates import generate as fose_generate, score as fose_score
    from phase6_degraded_corpus.src.generation.generate_graded_rule_groups import score_groups
    from phase6_degraded_corpus.src.generation.generate_meaning_graded import build_candidates, score as meaning_score, select as meaning_select
    from phase6_degraded_corpus.src.generation.generate_fluency_graded import candidates as fluency_candidates
    cfg, rows = checker_config(), read_jsonl(run / "structural.jsonl")
    ck = Checkers(cfg, device)
    acc = ck.acceptability([r["clean_simplification"] for r in rows])
    nli = ck.nli_probs([r["original"] for r in rows], [r["clean_simplification"] for r in rows])
    for r, a, n in zip(rows, acc, nli):
        r["clean_acceptability"], r["clean_nli_probabilities"], r["clean_entailment"] = a, n, n["entailment"]
    scores = {r["positive_id"]: r for r in rows}
    write_jsonl(run / "scored_clean.jsonl", rows)
    # MEANING uses the existing English candidate builder and unchanged checker/selector.
    meaning_in = [{"canonical_pair_id": r["positive_id"], "canonical_original_id": r["canonical_original_id"],
                   "original": r["original"], "clean": r["clean_simplification"], "corpus": r["positive_source"],
                   "split": r["split"], "clean_acceptability": r["clean_acceptability"],
                   "clean_entailment": r["clean_entailment"], "entailment_filter_pass": True} for r in rows]
    meaning = build_candidates(meaning_in, seed, 4); meaning_score(meaning, cfg, device)
    meaning_groups, meaning_stats = meaning_select(meaning, cfg)
    meaning_candidates = {r["canonical_pair_id"]: {c["text"]: c for c in r["candidates"]} for r in meaning}
    for group in meaning_groups:
        candidates_by_text = meaning_candidates[group["canonical_pair_id"]]
        for member in group["members"]:
            candidate = candidates_by_text.get(member["text"])
            if candidate and candidate.get("checks"):
                member["checks"] = candidate["checks"]
    write_jsonl(run / "groups/meaning_rules.jsonl", meaning_groups)
    # FLUENCY calls the selected Phase 6 candidate builder; only its input adapter is new.
    pool = run / "adapters/fluency_pool.jsonl"; review = run / "adapters/empty_review.json"
    write_jsonl(pool, [{"canonical_pair_id": r["positive_id"], "canonical_original_id": r["canonical_original_id"],
                        "original": r["original"], "clean_simplification": r["clean_simplification"],
                        "corpus": r["positive_source"], "clean_acceptability": r["clean_acceptability"]} for r in rows])
    review.write_text("{}\n")
    fluency = fluency_candidates(pool, set(), seed)
    flat = [(r, m) for r in fluency for m in r["members"] if m["level"] not in {"clean", "original_copy"}]
    fwd = ck.nli_probs([r["clean"] for r, _ in flat], [m["text"] for _, m in flat])
    back = ck.nli_probs([m["text"] for _, m in flat], [r["clean"] for r, _ in flat])
    for (_, m), f, b in zip(flat, fwd, back):
        m["meaning_kept"] = min(f["entailment"], b["entailment"]) >= .5
        m["checks"] = {"meaning_kept": m["meaning_kept"], "nli_forward": f, "nli_backward": b}
    write_jsonl(run / "groups/fluency.jsonl", fluency)
    # Rule axes: a single undo for every eligible pair; graded two-site groups where the recipe supports them.
    pairs, graded = [], []
    for r in rows:
        for axis, sites in r["eligible_sites"].items():
            base = {**r, "target_axis": axis}
            pairs.append({**base, "eligible_sites": {axis: sites}})
            if axis in {"OMIT", "SYN"} and len(sites) >= 2:
                ordered = sorted(sites, key=lambda s: stable_key(seed, f'{axis}:{r["positive_id"]}:{s}'))[:2]
                graded.append({**base, "sites": {"A": ordered[0], "B": ordered[1]}})
    scored_pairs = fose_score(fose_generate(pairs, cfg), cfg, device)
    scored_groups = score_groups(graded, cfg, device)
    write_jsonl(run / "groups/rule_pairs.jsonl", scored_pairs); write_jsonl(run / "groups/rule_graded.jsonl", scored_groups)
    return {"meaning": meaning_stats, "fluency_pairs": len(fluency), "rule_pairs": len(scored_pairs),
            "rule_graded": len(scored_groups)}


def add_clean_fields(run: Path) -> None:
    """Enrich LLM plans after clean checker scoring, without changing their planning decisions."""
    scored = {r["positive_id"]: r for r in read_jsonl(run / "scored_clean.jsonl")}
    for name in ("mod", "illoc", "contra"):
        rows = read_jsonl(run / f"plans/{name}.jsonl")
        for r in rows:
            s = scored[r["positive_id"]]
            r.update(clean_acceptability=s["clean_acceptability"], clean_nli_probabilities=s["clean_nli_probabilities"],
                     clean_entailment=s["clean_entailment"])
        write_jsonl(run / f"plans/{name}.jsonl", rows)


def score_contra(run: Path, device: str) -> dict:
    from phase6_degraded_corpus.src.evaluation.score_mmi_candidates import Checkers, diff_blocks, tokens
    cfg = checker_config(); ck = Checkers(cfg, device)
    rows = read_jsonl(run / "generations/contra.jsonl")
    flat = [(r, c) for r in rows for c in r["candidates"] if c.get("degraded")]
    acc = ck.acceptability([c["degraded"] for r, c in flat])
    nli = ck.nli_probs([r["original"] for r, c in flat], [c["degraded"] for r, c in flat])
    for (r, c), a, n in zip(flat, acc, nli):
        c["features"] = {"acceptability": a, "nli_original_degraded": n}
        c["checks"] = {"one_edit_block": len(diff_blocks(tokens(r["clean_simplification"]), tokens(c["degraded"]))) == 1,
                       "contradicts_original": n["contradiction"] >= .5,
                       "acceptable": a >= r["clean_acceptability"] - cfg["delta"]}
        c["valid"] = all(c["checks"].values())
    for r in rows:
        valid = [c.get("valid", False) for c in r["candidates"]]
        r["selected_index"] = valid.index(True) if any(valid) else None
    write_jsonl(run / "scored/contra.jsonl", rows)
    return {"rows": len(rows), "selected": sum(r["selected_index"] is not None for r in rows)}


def _out(base: dict, axis: str, level: str, score: float, text: str, method: str, checks: dict) -> dict:
    return {"positive_id": base["positive_id"], "axis": axis, "level": level, "target_score": score,
            "text": text, "method": method, "checks": checks}


def materialize(run: Path, output: Path) -> dict:
    """Flatten selected Phase 6 groups to the training-corpus smoke contract."""
    base = {r["positive_id"]: r for r in read_jsonl(run / "scored_clean.jsonl")}
    outputs = {axis: [] for axis in AXES}
    clean_checks = lambda r: {"clean_entailment": r["clean_entailment"], "clean_acceptability": r["clean_acceptability"]}
    # MEANING: selected deterministic levels plus Qwen v4 contradiction where it passes.
    for g in read_jsonl(run / "groups/meaning_rules.jsonl"):
        b = base[g["canonical_pair_id"]]
        for m in g["members"]:
            if m["level"] == "original_copy": continue
            outputs["MEANING"].append(_out(b, "MEANING", m["level"], m["target_score"], m["text"],
                                                   "generate_meaning_graded.py", m.get("checks", clean_checks(b))))
    for r in read_jsonl(run / "scored/contra.jsonl"):
        if r["selected_index"] is not None:
            b, c = base[r["canonical_pair_id"]], r["candidates"][r["selected_index"]]
            outputs["MEANING"].append(_out(b, "MEANING", "contradiction", 0.0, c["degraded"],
                                                   "meaning_contradict_v4.json", c["checks"]))
    # FLUENCY: retain only meaning-preserving errors, with the recipe's levels.
    targets = {"clean": 1.0, "also_trim": 1.0, "minor": .67, "major": .33, "severe": 0.0}
    for g in read_jsonl(run / "groups/fluency.jsonl"):
        b = base[g["canonical_pair_id"]]
        valid = [m for m in g["members"] if m["level"] == "clean" or m.get("meaning_kept")]
        if not any(m["level"] not in {"clean", "original_copy", "also_trim"} for m in valid): continue
        for m in valid:
            if m["level"] == "original_copy": continue
            outputs["FLUENCY"].append(_out(b, "FLUENCY", m["level"], targets[m["level"]], m["text"],
                                                   "generate_fluency_graded.py", m.get("checks", clean_checks(b))))
    # OMIT/SYN prefer valid two-site groups; EXPL uses the established one-site method.
    graded = {g["positive_id"] + ":" + g["target_axis"]: g for g in read_jsonl(run / "groups/rule_graded.jsonl") if g["valid"]}
    for key, g in graded.items():
        b, axis = base[g["positive_id"]], g["target_axis"]
        mild = g["versions"][g["mild_version"]]
        outputs[axis] += [_out(b, axis, "clean", 1.0, b["clean_simplification"], "generate_graded_rule_groups.py", clean_checks(b)),
                          _out(b, axis, "mild", .5, mild["degraded"], "generate_graded_rule_groups.py", mild["checks"]),
                          _out(b, axis, "major", 0.0, g["versions"]["AB"]["degraded"], "generate_graded_rule_groups.py", g["versions"]["AB"]["checks"])]
    for r in read_jsonl(run / "groups/rule_pairs.jsonl"):
        axis, key = r["target_axis"], r["positive_id"] + ":" + r["target_axis"]
        if not r["valid"] or key in graded: continue
        b = base[r["positive_id"]]
        outputs[axis] += [_out(b, axis, "clean", 1.0, b["clean_simplification"], "generate_s1_rules.py", clean_checks(b)),
                          _out(b, axis, "major", 0.0, r["degraded_simplification"], "generate_s1_rules.py", r["checks"])]
    # MOD and ILLOC selected candidates only.
    mod_front = {r["canonical_pair_id"]: r for r in read_jsonl(run / "scored/mod_fronting.jsonl")}
    mod_reorder = {r["canonical_pair_id"]: r for r in read_jsonl(run / "scored/mod_reorder.jsonl")}
    for g in read_jsonl(run / "groups/mod.jsonl"):
        if not g["valid"]: continue
        b = base[g["canonical_pair_id"]]
        front = mod_front[g["canonical_pair_id"]]
        front_checks = front["candidates"][front["selected_index"]]["checks"]
        strong_checks = mod_reorder[f'{g["canonical_pair_id"]}#AB']["candidates"][0]["checks"]
        outputs["MOD"] += [_out(b, "MOD", "clean", 1.0, b["clean_simplification"], "plan_mod_graded.py + generate_mmi_v2.py", clean_checks(b)),
                           _out(b, "MOD", "mild", .5, g["versions"]["A"]["degraded"], "plan_mod_graded.py + generate_mmi_v2.py", front_checks),
                           _out(b, "MOD", "major", 0.0, g["versions"]["AB"]["degraded"], "plan_mod_graded.py + generate_mmi_v2.py", strong_checks)]
    controls = {r["canonical_pair_id"]: r for r in read_jsonl(run / "scored/illoc_control.jsonl")}
    for r in read_jsonl(run / "scored/illoc.jsonl"):
        if r["selected_index"] is None: continue
        b, c = base[r["canonical_pair_id"]], r["candidates"][r["selected_index"]]
        outputs["ILLOC"].append(_out(b, "ILLOC", "clean", 1.0, b["clean_simplification"], "illoc_indirect_v4.json", clean_checks(b)))
        control = controls.get(r["canonical_pair_id"])
        if control and control["selected_index"] is not None:
            cc = control["candidates"][control["selected_index"]]
            outputs["ILLOC"].append(_out(b, "ILLOC", "direct_control", 1.0, cc["degraded"], "illoc_indirect_v4.json", cc["checks"]))
        outputs["ILLOC"].append(_out(b, "ILLOC", "indirect", 0.0, c["degraded"], "illoc_indirect_v4.json", c["checks"]))
    output.mkdir(parents=True, exist_ok=True)
    for axis, rows in outputs.items():
        write_jsonl(output / f"{axis.lower()}.jsonl", rows)
    stats = {axis: {"rows": len(rows), "groups": len({r["positive_id"] for r in rows}),
                    "levels": dict(Counter(r["level"] for r in rows)),
                    "sources": dict(Counter(base[r["positive_id"]]["positive_source"] for r in rows))}
             for axis, rows in outputs.items()}
    (output / "materialize_report.json").write_text(json.dumps(stats, indent=2) + "\n")
    return stats


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("prepare", "score-rules", "enrich-plans", "score-contra", "materialize"))
    p.add_argument("--positives", type=Path); p.add_argument("--run", type=Path, required=True)
    p.add_argument("--seed", type=int, default=20261118); p.add_argument("--size", type=int, default=200)
    p.add_argument("--device", default="cuda"); args = p.parse_args()
    for d in ("plans", "groups", "generations", "scored", "adapters"):
        (args.run / d).mkdir(parents=True, exist_ok=True)
    if args.stage == "prepare": result = prepare(args.positives, args.run, args.seed, args.size)
    elif args.stage == "score-rules": result = score_rules(args.run, args.seed, args.device)
    elif args.stage == "enrich-plans": add_clean_fields(args.run); result = {"enriched": True}
    elif args.stage == "score-contra": result = score_contra(args.run, args.device)
    else: result = materialize(args.run, args.run.parent)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
