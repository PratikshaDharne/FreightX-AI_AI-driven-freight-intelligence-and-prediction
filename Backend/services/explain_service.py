"""Exact Shapley attribution over 8 feature groups (interventional, against a background sample of training rows).
The contributions sum exactly to: prediction - mean background prediction."""
import itertools, math
import numpy as np, pandas as pd
from Backend.ml.features import GROUPS, FEATURES

def shapley(model, row: dict, background: pd.DataFrame, feats=None, derive=None):
    feats = feats or FEATURES; groups = dict(GROUPS)
    if "annual_volume_ratio" in feats: groups["volume"] = {"label": "Contract Volume (liftings per year)", "dataset": "Shipment inputs", "cols": ["annual_volume_ratio"]}
    keys = list(groups); n = len(keys); masks = np.arange(2 ** n); nb = len(background)
    big = pd.concat([background] * len(masks), ignore_index=True)
    mrep = np.repeat(masks, nb)
    for gi, k in enumerate(keys):
        sel = ((mrep >> gi) & 1) == 1
        for c in groups[k]["cols"]:
            col = big[c].to_numpy(copy=True) if big[c].dtype != object else big[c].to_numpy(dtype=object, copy=True)
            col[sel] = row[c]; big[c] = col
    big = derive(big) if derive is not None else big
    pred = model.predict(big[feats]).reshape(len(masks), nb).mean(axis=1)
    fact = [math.factorial(i) for i in range(n + 1)]
    phi = np.zeros(n)
    for i in range(n):
        for m in masks:
            if (m >> i) & 1: continue
            s = bin(m).count("1"); w = fact[s] * fact[n - s - 1] / fact[n]
            phi[i] += w * (pred[m | (1 << i)] - pred[m])
    base = float(pred[0]); full = float(pred[-1]); exact_ok = bool(abs(base + phi.sum() - full) < 1e-6)
    out = [{"group": k, "label": groups[k]["label"], "dataset": groups[k]["dataset"], "impact": round(float(phi[i]), 4)} for i, k in enumerate(keys)]
    out.sort(key=lambda x: -abs(x["impact"]))
    return {"base_value": round(base, 4), "prediction": round(full, 4), "contributions": out, "exact_ok": exact_ok, "background_rows": nb}
