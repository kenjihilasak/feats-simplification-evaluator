"""Kendall tau of every axis against its own human judgement, with bootstrap by original."""
import json, re, sys, collections
from pathlib import Path
import numpy as np
from scipy.stats import kendalltau
AX = "MEANING FLUENCY OMIT SYN EXPL COMP SYNT MOD ILLOC".split()
R = Path("/scratch/pjbd103/feats-simplification-evaluator")
D = R / "phase7_feats_training/runs/pipeline_v1/evaluation_dimensions"
rows = [json.loads(l) for l in (D / "input.jsonl").open()]
norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
asset = set()
for l in (R / "phase7_feats_training/runs/pipeline_v1/human_stage/data").glob("*.jsonl"):
    for x in l.open(): asset.add(norm(json.loads(x)["original"]))
train = {norm(json.loads(l)["original"]) for l in (R / "phase7_feats_training/runs/pipeline_v1/data_10k/train.jsonl").open()}
for d in sorted({r["dataset"] for r in rows}):
    o = {norm(r["original"]) for r in rows if r["dataset"] == d}
    print("overlap", d, "originals", len(o), "SimpEval-ASSET", len(o & asset), "synthetic train", len(o & train))
rng = np.random.default_rng(17)
def tau(x, y): return float(kendalltau(x, y).statistic)
def boot(x, y, oid, x2=None, reps=1000):
    g = collections.defaultdict(list)
    for i, v in enumerate(oid): g[v].append(i)
    ids = list(g); out = []
    for _ in range(reps):
        s = np.concatenate([g[ids[j]] for j in rng.integers(0, len(ids), len(ids))])
        out.append(tau(x[s], y[s]) - (tau(x2[s], y[s]) if x2 is not None else 0))
    return [round(float(v), 3) for v in np.nanpercentile(out, [2.5, 97.5])]
sets = {}
for ax in ("SYN", "OMIT", "EXPL", "SYNT", "MOD"):
    sets[f"salsa/{ax}/net"] = ("salsa", ax, "net", lambda r, a=ax: r["dataset"] == "salsa")
    sets[f"salsa/{ax}/quality"] = ("salsa", ax, "quality", lambda r, a=ax: r["dataset"] == "salsa" and r["targets"][a]["annotators_with_edit"] >= 2)
sets["salsa/MEANING/net"] = ("salsa", "MEANING", "net", lambda r: r["dataset"] == "salsa")
for d in ("simplicity_da", "human_likert", "simpeval22_da", "simpeval22_likert"):
    for ax in ("MEANING", "FLUENCY"):
        sets[f"{d}/{ax}/net"] = (d, ax, "net", lambda r, d=d, a=ax: r["dataset"] == d and a in r["targets"])
S = {p.stem: {(x["original"], x["candidate"]): x for x in map(json.loads, p.open())} for p in sorted((D / "scores").glob("*.jsonl"))}
print(len(S), "score files")
# annotator agreement ceiling (SALSA net)
for ax in ("SYN", "OMIT", "EXPL", "SYNT", "MOD", "MEANING"):
    P = np.array([r["targets"][ax]["per_annotator_net"] for r in rows if r["dataset"] == "salsa"])
    print("annotator tau", ax, round(np.mean([tau(P[:, i], P[:, j]) for i in range(3) for j in range(i)]), 3))
# baselines: NLI/CoLA/length/REFeREE/LENS where cached (simpeval outputs)
base = {}
f = R / "phase7_feats_training/runs/pipeline_v1/evaluation_full/10k/gemma/seed_17/simpeval_scored.jsonl"
for x in map(json.loads, f.open()):
    base[(norm(x["original"]), norm(x["candidate"]))] = x
for nm in ("simplicity_da", "human_likert"):
    pass
res = {}
for key, (d, ax, kind, flt) in sets.items():
    use = [r for r in rows if flt(r)]
    y = np.array([r["targets"][ax][kind] for r in use], float); oid = [r["original_id"] for r in use]
    res[key] = {"n": len(use)}
    length = np.array([len(r["candidate"].split()) / max(1, len(r["original"].split())) for r in use])
    res[key]["length_ratio"] = tau(length, y)
    for m, sc in S.items():
        hum = m.startswith("hum")
        keep = np.array([not (hum and norm(r["original"]) in asset) for r in use])
        v = np.array([sc[(r["original"], r["candidate"])][ax] for r in use])
        am = np.array([sc[(r["original"], r["candidate"])]["axis_mean"] for r in use])
        oth = {a: tau(np.array([sc[(r["original"], r["candidate"])][a] for r in use])[keep], y[keep]) for a in AX}
        e = {"n": int(keep.sum()), "own": tau(v[keep], y[keep]), "axis_mean": tau(am[keep], y[keep]), "by_axis": oth}
        if m.startswith("syn_10k") and m.endswith("_17") and not key.startswith("simpeval22"):
            e["ci"] = boot(v, y, oid)
        res[key][m] = e
    sub = [i for i, r in enumerate(use) if (norm(r["original"]), norm(r["candidate"])) in base]
    if len(sub) > 50:
        res[key]["baseline_n"] = len(sub); B = {}
        for b in ("referee_score", "lens_salsa_score", "nli_bidirectional_entailment", "acceptability"):
            B[b] = tau([base[(norm(use[i]["original"]), norm(use[i]["candidate"]))][b] for i in sub], y[sub])
        for mm in ("e5", "ezjev", "gemma", "octen"):
            B["ours_" + mm] = float(np.mean([tau([S[f"syn_10k_{mm}_{s}"][(use[i]["original"], use[i]["candidate"])][ax] for i in sub], y[sub]) for s in (17, 29, 43)]))
        res[key]["baselines"] = B
json.dump(res, (D / "results_axes.json").open("w"), indent=1)
for key, e in res.items():
    print("\n##", key, "n", e["n"], "length", round(e["length_ratio"], 3))
    for mm in ("e5", "ezjev", "gemma", "octen"):
        v = [e[f"syn_10k_{mm}_{s}"]["own"] for s in (17, 29, 43)]; am = [e[f"syn_10k_{mm}_{s}"]["axis_mean"] for s in (17, 29, 43)]
        best = {a: np.mean([e[f"syn_10k_{mm}_{s}"]["by_axis"][a] for s in (17, 29, 43)]) for a in AX}
        rank = sorted(best, key=best.get, reverse=True)
        print(f"{mm:6s} own {np.mean(v):.3f} [{min(v):.3f},{max(v):.3f}] ci17 {e[f'syn_10k_{mm}_17'].get('ci')} axis_mean {np.mean(am):.3f} best axes {rank[:3]} own rank {rank.index(key.split('/')[1])+1}")
    for mm, s in (("e5", 17), ("ezjev", 17), ("gemma", 29), ("octen", 17)):
        z = "5k"; print(f"  5k {mm} {s}: before {e[f'syn_5k_{mm}_{s}']['own']:.3f} after {e[f'hum_5k_{mm}_{s}']['own']:.3f} (n {e[f'hum_5k_{mm}_{s}']['n']}) | 10k/17 before {e[f'syn_10k_{mm}_17']['own']:.3f} after {e[f'hum_10k_{mm}_17']['own']:.3f}")
    if "baselines" in e: print("  subset", e["baseline_n"], {k: round(v, 3) for k, v in e["baselines"].items()})
