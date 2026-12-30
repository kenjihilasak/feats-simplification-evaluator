"""How to compute OVERALL from a synthetic (06) checkpoint: compare combinations on the human CV folds.

  score  one GPU pass per axis: 9 axis scores, the OVERALL output and the pooled OVERALL-prompt embedding,
         for every item of the 6 CV folds (each item is in exactly one test fold) and SimpEval 2022
  fit    per fold, fit on train, report on test; then fit on all CV data and report SimpEval 2022:
           mean9   mean of the 9 axis scores (no training)
           linear  ridge on the 9 axis scores (9 weights), target = SimpEval-ASSET overall z-score
           probe   ridge on the frozen pooled embedding (= 10th head with the body frozen)
"""
import argparse, json
from pathlib import Path

import numpy as np

AXES = ("OMIT", "SYN", "EXPL", "COMP", "SYNT", "MOD", "ILLOC", "MEANING", "FLUENCY")


def items(fold_dir: Path, s2022: Path):
    from evaluation_loaders import load_simpeval_2022
    seen, out = set(), []
    for k in range(6):
        for line in open(fold_dir / f"fold_{k}" / "test.jsonl"):
            r = json.loads(line)
            key = (r["original"], r["candidate"])
            if key not in seen:
                seen.add(key); out.append({"original": r["original"], "candidate": r["candidate"]})
    for r in load_simpeval_2022(s2022):
        key = (r["original"], r["candidate"])
        if key not in seen:
            seen.add(key); out.append({"original": r["original"], "candidate": r["candidate"]})
    return out


def cmd_score(a):
    import torch
    from human_stage_common import load_human_model, prompt
    cfg, max_length, tok, backbone, head = load_human_model(str(a.checkpoint), a.model_config, a.cache_dir, trainable=False)
    if cfg["mode"] == "full":
        backbone = backbone.to("cuda")
    head = head.to(device="cuda", dtype=torch.float32)
    backbone.eval()
    texts = items(a.fold_dir, a.simpeval_2022)
    scores = np.zeros((len(texts), 10), dtype=np.float32)
    emb = None
    for j, axis in enumerate(AXES + ("OVERALL",)):
        if cfg["variant"] == "B" and j > 0:   # one pass gives every output for 9 heads
            break
        for s in range(0, len(texts), a.batch_size):
            rows = [{**t, "axis": axis} for t in texts[s:s + a.batch_size]]
            with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
                enc = tok([prompt(r, cfg["variant"]) for r in rows], padding=True, truncation=True,
                          max_length=max_length, return_tensors="pt").to("cuda")
                st = backbone(**enc).last_hidden_state
                if cfg["pooling"] == "mean":
                    m = enc["attention_mask"].unsqueeze(-1)
                    pooled = (st * m).sum(1) / m.sum(1).clamp_min(1)
                else:
                    idx = enc["attention_mask"].sum(1) - 1
                    pooled = st[torch.arange(st.shape[0], device="cuda"), idx]
                raw = head(pooled.float()).float()
            if cfg["variant"] == "B":
                scores[s:s + len(rows), :9] = raw[:, :9].sigmoid().cpu().numpy()
                scores[s:s + len(rows), 9] = raw[:, 9].cpu().numpy()
            else:
                v = raw[:, 0]
                scores[s:s + len(rows), j] = (v if axis == "OVERALL" else v.sigmoid()).cpu().numpy()
            if axis == "OVERALL" or cfg["variant"] == "B":
                if emb is None:
                    emb = np.zeros((len(texts), pooled.shape[1]), dtype=np.float32)
                emb[s:s + len(rows)] = pooled.float().cpu().numpy()
        print(axis, flush=True)
    a.output.mkdir(parents=True, exist_ok=True)
    np.save(a.output / "scores.npy", scores); np.save(a.output / "emb.npy", emb)
    (a.output / "texts.jsonl").write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in texts))
    print("SCORED", len(texts))


def cmd_fit(a):
    from scipy.stats import kendalltau, pearsonr
    from evaluation_loaders import load_simpeval_2022
    from evaluate_pipeline import bootstrap
    d = a.scored
    scores, emb = np.load(d / "scores.npy"), np.load(d / "emb.npy")
    index = {(t["original"], t["candidate"]): i for i, t in enumerate(map(json.loads, open(d / "texts.jsonl")))}

    def load(k, part):
        return [json.loads(l) for l in open(a.fold_dir / f"fold_{k}" / f"{part}.jsonl")]

    def feats(rows, kind):
        ix = [index[(r["original"], r["candidate"])] for r in rows]
        return scores[ix, :9] if kind == "linear" else emb[ix]

    def ridge(X, y, alpha):
        mu, sd = X.mean(0), X.std(0) + 1e-8
        Z = (X - mu) / sd
        w = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
        return lambda Xn: ((Xn - mu) / sd) @ w + y.mean()

    alphas = np.logspace(-2, 5, 15)
    chosen = {"linear": [], "probe": []}

    def predict(kind, train, test, dev=None):
        if kind == "mean9":
            return scores[[index[(r["original"], r["candidate"])] for r in test], :9].mean(1)
        if kind == "head10":
            return scores[[index[(r["original"], r["candidate"])] for r in test], 9]
        tr = [r for r in train if r["dataset"] == "simpeval_asset"]   # OVERALL target exists only here
        X, y = feats(tr, kind), np.array([r["target_score"] for r in tr])
        if dev is not None:   # alpha chosen on the fold's dev ASSET rows
            dv = [r for r in dev if r["dataset"] == "simpeval_asset"]
            Xd, yd = feats(dv, kind), [r["target_score"] for r in dv]
            alpha = max(alphas, key=lambda al: kendalltau(ridge(X, y, al)(Xd), yd)[0])
            chosen[kind].append(float(alpha))
            dX = np.vstack([X, Xd]); dy = np.concatenate([y, yd])
            return ridge(dX, dy, alpha)(feats(test, kind))
        return ridge(X, y, float(np.median(chosen[kind])))(feats(test, kind))

    kinds = ["mean9", "head10", "linear", "probe"]
    res = {k: {} for k in kinds}
    for k in range(6):
        train, dev, test = load(k, "train"), load(k, "dev"), load(k, "test")
        for kind in kinds:
            p = predict(kind, train, test, dev)
            for r, v in zip(test, p):
                r["_p"] = float(v)
            asset = [r for r in test if r["dataset"] == "simpeval_asset"]
            m = {"asset_tau": kendalltau([r["_p"] for r in asset], [r["target_score"] for r in asset])[0]}
            for ds in ("simplicity_da", "human_likert"):
                for asp in ("meaning", "fluency", "simplicity"):
                    rr = [r for r in test if r["dataset"] == ds and r["aspect"] == asp]
                    m[f"{ds}_{asp}"] = pearsonr([r["_p"] for r in rr], [r["target_score"] for r in rr])[0]
            for key, v in m.items():
                res[kind].setdefault(key, []).append(float(v))
    summary = {kind: {key: float(np.mean(v)) for key, v in m.items()} for kind, m in res.items()}
    every = [r for k in range(6) for r in load(k, "test")]
    s22 = load_simpeval_2022(a.simpeval_2022)
    for kind in kinds:
        p = predict(kind, every, s22)
        rows = [{**r, "score": float(v)} for r, v in zip(s22, p)]
        summary[kind]["simpeval_2022"] = bootstrap(rows, "score", 1000, 17)["kendall_tau"]
    summary["alphas"] = chosen
    (d / "fit.json").write_text(json.dumps(summary, indent=1))
    for kind in kinds:
        s = summary[kind]
        print(f"{kind:7s} ASSET {s['asset_tau']:.3f}  DA M/F/S {s['simplicity_da_meaning']:.3f}/{s['simplicity_da_fluency']:.3f}/"
              f"{s['simplicity_da_simplicity']:.3f}  2022 {s['simpeval_2022']['estimate']:.3f} {s['simpeval_2022']['ci95']}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--checkpoint", type=Path, required=True); s.add_argument("--model-config", type=Path, required=True)
    s.add_argument("--cache-dir", type=Path, required=True); s.add_argument("--batch-size", type=int, default=16)
    s.add_argument("--output", type=Path, required=True)
    f = sub.add_parser("fit"); f.add_argument("--scored", type=Path, required=True)
    for x in (s, f):
        x.add_argument("--fold-dir", type=Path, required=True); x.add_argument("--simpeval-2022", type=Path, required=True)
    a = p.parse_args()
    {"score": cmd_score, "fit": cmd_fit}[a.cmd](a)


if __name__ == "__main__":
    main()
