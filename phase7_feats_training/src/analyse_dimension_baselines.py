"""Baselines (NLI, CoLA, LENS-SALSA, REFeREE) and same-output before/after for Simplicity-DA and Human-Likert."""
import json, re
from pathlib import Path
import numpy as np
from scipy.stats import kendalltau
R = Path("/scratch/pjbd103/feats-simplification-evaluator"); Q = R / "phase7_feats_training/runs"; D = Q / "pipeline_v1/evaluation_dimensions"
rd = lambda p: [json.loads(l) for l in open(p)]
norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
tau = lambda x, y: float(kendalltau(x, y).statistic)
rows = rd(D / "input.jsonl"); P = Q / "axis_validation_v1/baselines/predictions"
B, meta = {}, {}
for f in ("simplicity_da_neural", "human_likert_neural", "all_lens_salsa", "all_referee"):
    for x in rd(P / f"{f}.jsonl"):
        B.setdefault(x.get("evaluation_id") or x.get("pair_id"), {}).update({k: v for k, v in x.items() if isinstance(v, (int, float))})
for a in ("axis_validation_v1", "fluency_v2"):
    for n in ("simplicity_da", "human_likert"):
        for x in rd(Q / a / f"data/evaluation/{n}.jsonl"):
            if x["evaluation_id"] in B:
                meta[(x["original"], x["candidate"])] = x["evaluation_id"]
asset = {norm(x["original"]) for p in (Q / "pipeline_v1/human_stage/data").glob("*.jsonl") for x in rd(p)}
S = {p.stem: {(x["original"], x["candidate"]): x for x in rd(p)} for p in (D / "scores").glob("*.jsonl")}
for d in ("simplicity_da", "human_likert"):
    for ax in ("MEANING", "FLUENCY"):
        use = [r for r in rows if r["dataset"] == d and ax in r["targets"] and (r["original"], r["candidate"]) in meta]
        y = np.array([r["targets"][ax]["net"] for r in use]); k = [(r["original"], r["candidate"]) for r in use]
        print(d, ax, len(use),
              {c: round(tau([B[meta[i]][c] for i in k], y), 3) for c in ("nli_bidirectional_entailment", "acceptability", "lens_salsa_score", "referee_score")},
              {m: round(float(np.mean([tau([S[f"syn_10k_{m}_{s}"][i][ax] for i in k], y) for s in (17, 29, 43)])), 3) for m in ("e5", "ezjev", "gemma", "octen")})
        sub = [r for r in rows if r["dataset"] == d and ax in r["targets"] and norm(r["original"]) not in asset]
        y = np.array([r["targets"][ax]["net"] for r in sub]); k = [(r["original"], r["candidate"]) for r in sub]
        for nm, m, s in (("5k", "gemma", 29), ("10k", "gemma", 17), ("10k", "ezjev", 17), ("10k", "octen", 17), ("10k", "e5", 17)):
            print("  same outputs", len(sub), nm, m, *[round(tau([S[f"{h}_{nm}_{m}_{s}"][i][ax] for i in k], y), 3) for h in ("syn", "hum")])
