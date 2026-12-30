"""Pre-specified analysis of the off-axis experiment (criteria in runs/pipeline_v1/offaxis/CRITERIA.md)."""
import collections, itertools, json
from pathlib import Path
import numpy as np
from scipy.stats import kendalltau
from contracts import AXES
from train_pipeline_offaxis import OVERLAPPING
R = Path("/scratch/pjbd103/feats-simplification-evaluator/phase7_feats_training/runs/pipeline_v1")
D = R / "offaxis"
rd = lambda p: [json.loads(l) for l in open(p)]
rows = rd(R / "evaluation_dimensions/input.jsonl")
T = [("salsa", a) for a in ("SYN", "OMIT", "EXPL", "SYNT", "MOD", "MEANING")] + [("simpeval22_da", "MEANING"), ("simpeval22_likert", "MEANING")]
tau = lambda x, y: float(kendalltau(x, y).statistic)
M = ("e5", "ezjev", "gemma", "octen"); SD = (17, 29, 43)
rng = np.random.default_rng(17)
H, spill, inter, dev, mats = {}, {}, {}, {}, {}
for w in (0, 1):
    for m in M:
        for s in SD:
            d = D / f"w{w}/{m}/seed_{s}"; k = (w, m, s)
            H[k] = {(x["original"], x["candidate"]): x for x in rd(d / "human_scored.jsonl")}
            g = collections.defaultdict(dict)
            for x in rd(d / "dev_scored.jsonl"):
                g[x["group_id"]][x["kind"]] = x
            mat = np.zeros((9, 9)); n = np.zeros(9)
            for e in g.values():
                i = AXES.index(e["clean"]["degraded_axis"]); n[i] += 1
                mat[i] += [e["clean"][a] - e["worst"][a] for a in AXES]
            mat /= n[:, None]; mats[k] = mat
            off = [(i, j) for i in range(9) for j in range(9) if i != j and frozenset((AXES[i], AXES[j])) not in OVERLAPPING]
            spill[k] = float(np.mean([mat[i, j] for i, j in off]) / np.mean(np.diag(mat)))
            sim = [H[k][(r["original"], r["candidate"])] for r in rows if r["dataset"] == "simpeval22_da"]
            X = np.array([[x[a] for a in AXES] for x in sim]); c = np.corrcoef(X.T)
            inter[k] = float(np.mean([c[i, j] for i, j in itertools.combinations(range(9), 2)]))
            dev[k] = json.load(open(d / "run.json"))["best_dev_kendall_tau"]
def val(w, m, r, ax): return np.mean([H[(w, m, s)][(r["original"], r["candidate"])][ax] for s in SD])
for m in M:
    print(f"\n{m}")
    for nm, dct in (("spillover", spill), ("inter-axis r", inter), ("dev tau", dev)):
        print(f"  {nm:13s} w0 {np.mean([dct[(0,m,s)] for s in SD]):.3f} {[round(dct[(0,m,s)],2) for s in SD]}  w1 {np.mean([dct[(1,m,s)] for s in SD]):.3f} {[round(dct[(1,m,s)],2) for s in SD]}")
    U = []; per = {}
    for ds, ax in T:
        use = [r for r in rows if r["dataset"] == ds]
        a, b = (np.array([val(w, m, r, ax) for r in use]) for w in (0, 1))
        y = np.array([r["targets"][ax]["net"] for r in use]); o = np.array([r["original_id"] if ds == "salsa" else r["original_id"] for r in use])
        # cluster key = original text, so the sets that share outputs are resampled together
        o = np.array([" ".join(r["original"].split()) for r in use])
        U.append((a, b, y, o)); per[f"{ds}/{ax}"] = (np.mean([tau([H[(0,m,s)][(r["original"], r["candidate"])][ax] for r in use], y) for s in SD]),
                                                    np.mean([tau([H[(1,m,s)][(r["original"], r["candidate"])][ax] for r in use], y) for s in SD]))
    ids = sorted(set(itertools.chain.from_iterable(o for *_, o in U)))
    idx = [{i: np.where(o == i)[0] for i in ids} for *_, o in U]
    def stat(sel):
        v = []
        for (a, b, y, o), ix in zip(U, idx):
            s = np.concatenate([ix[i] for i in sel if len(ix[i])]); v.append(tau(b[s], y[s]) - tau(a[s], y[s]))
        return float(np.mean(v))
    point = stat(ids); bs = [stat([ids[j] for j in rng.integers(0, len(ids), len(ids))]) for _ in range(1000)]
    print(f"  H3 mean tau change {point:+.3f} CI {np.round(np.percentile(bs,[2.5,97.5]),3)}")
    for k, (x, y_) in per.items(): print(f"    {k:26s} {x:.3f} -> {y_:.3f}")
    print("  own drop by axis w0", dict(zip(AXES, np.round(np.mean([np.diag(mats[(0,m,s)]) for s in SD], 0), 2))))
    mm = np.mean([mats[(0, m, s)] for s in SD], 0)
    big = sorted([(round(mm[i, j], 2), AXES[i], AXES[j]) for i in range(9) for j in range(9) if i != j and frozenset((AXES[i], AXES[j])) not in OVERLAPPING], reverse=True)[:5]
    print("  largest spillovers w0 (drop, degraded, also lowered)", big)
