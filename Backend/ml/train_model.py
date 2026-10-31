"""Trains and evaluates every FreightX AI v2 model and writes artifacts to Backend/artifacts/.

Cost models (all ML, trained on shipments_training_synthetic.csv built from the six datasets):
  voyage   freight rate under a voyage charter (USD/t)          tc_hire  time-charter hire (USD/day)
  tc_cost  all-in cost to the charterer under a time charter (USD/t, hire + bunkers + port fees + delay days)
  coa      contract-of-affreightment rate (USD/t, needs >= 3 liftings per year)
Operational models: transit time (days), fixture lead time = vessel availability (days), delay risk (probability).
Forecasting model: monthly benchmark rate 1-6 months ahead from Dataset 6 (backtested against seasonal-naive).
Selection is time-based: train 2018-2022, validate 2023, test 2024 (never used for fitting, selection or interval calibration).
Only information available at the forecast cutoff is used (see features.py). Dry-bulk (bulk carrier) shipments only.
Training REFUSES simulated data unless you pass --allow-synthetic (then every output is labelled synthetic).
Run:  python -m Backend.ml.train_model [--allow-synthetic]
"""
import os, json, time, datetime as dt, warnings
import numpy as np, pandas as pd, joblib, sklearn
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.base import clone
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor, GradientBoostingRegressor, HistGradientBoostingRegressor, HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, roc_auc_score, brier_score_loss, accuracy_score, f1_score
from Backend.ml.features import FEATURES, COA_FEATURES, CAT, GROUPS, TARGETS, RAW, NUM_RAW, load_tables, merge_context, add_derived, LAGS
from Backend.ml.validate_data import validate
from Backend.ml.domain import MODES
from Backend.ml.ensemble import AvgEnsemble, CalibratedRisk
from Backend.ml.generate_datasets import PATHS, D

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(ROOT, "Backend", "artifacts")
MODEL_FILE = "freightx_v2_models.joblib"
RNG = 42
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)

def pre(feats, scale=False):
    num = [c for c in feats if c not in CAT]
    return ColumnTransformer([("n", StandardScaler() if scale else "passthrough", num), ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), [c for c in feats if c in CAT])])

def metrics(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return {"mae": round(float(mean_absolute_error(y, p)), 4), "rmse": round(float(np.sqrt(mean_squared_error(y, p))), 4), "r2": round(float(r2_score(y, p)), 4),
            "mape_pct": round(float(np.mean(np.abs((y - p) / np.where(y == 0, 1, y))) * 100), 3), "median_ae": round(float(np.median(np.abs(y - p))), 4)}

def hgb(**kw):
    b = dict(max_iter=700, early_stopping=True, n_iter_no_change=30, validation_fraction=0.1, random_state=RNG); b.update(kw); return HistGradientBoostingRegressor(**b)

def candidates(feats, full):
    c = {"Ridge": Pipeline([("p", pre(feats, True)), ("m", Ridge(alpha=3.0))]),
         "ExtraTrees": Pipeline([("p", pre(feats)), ("m", ExtraTreesRegressor(n_estimators=100 if full else 60, max_features=0.6, min_samples_leaf=3, n_jobs=-1, random_state=RNG))])}
    if full:
        c["RandomForest"] = Pipeline([("p", pre(feats)), ("m", RandomForestRegressor(n_estimators=80, max_features=0.4, min_samples_leaf=4, n_jobs=-1, random_state=RNG))])
        c["GradientBoosting"] = Pipeline([("p", pre(feats)), ("m", GradientBoostingRegressor(n_estimators=220, max_depth=4, learning_rate=0.08, subsample=0.7, random_state=RNG))])
    return c

HGB_GRID = [dict(learning_rate=0.08, max_leaf_nodes=31), dict(learning_rate=0.05, max_leaf_nodes=63, l2_regularization=1.0), dict(learning_rate=0.1, max_leaf_nodes=31, min_samples_leaf=40)]

def fit_regressor(key, df, full=False):
    """Compares candidates on the validation year, refits the winner on train+validation, scores once on the test year."""
    ycol, feats = TARGETS[key]
    d = df if key != "coa" else df[df.annual_volume_ratio >= 3]
    tr, va, te, trva = d[d.year <= 2022], d[d.year == 2023], d[d.year == 2024], d[d.year <= 2023]
    X = lambda x: x[feats]; res = {}; fitted = {}
    for n, pipe in candidates(feats, full).items():
        s = time.time(); pipe.fit(X(tr), tr[ycol]); res[n] = {"val": metrics(va[ycol], pipe.predict(X(va))), "fit_seconds": round(time.time() - s, 1)}; fitted[n] = pipe
    best = None
    for cfg in (HGB_GRID if full else HGB_GRID[:2]):
        pipe = Pipeline([("p", pre(feats)), ("m", hgb(**cfg))]).fit(X(tr), tr[ycol]); m = metrics(va[ycol], pipe.predict(X(va)))
        if best is None or m["rmse"] < best[0]: best = (m["rmse"], pipe, m, cfg)
    res["HistGradientBoosting"] = {"val": best[2], "params": best[3]}; fitted["HistGradientBoosting"] = best[1]
    ranked = sorted(fitted, key=lambda k: res[k]["val"]["rmse"])
    if full:
        pe = np.mean([fitted[k].predict(X(va)) for k in ranked[:2]], axis=0); res["Ensemble(" + "+".join(ranked[:2]) + ")"] = {"val": metrics(va[ycol], pe), "members": ranked[:2]}
    sel = min(res, key=lambda k: res[k]["val"]["rmse"])
    def refit(name):
        if name.startswith("Ensemble"): return AvgEnsemble([refit(k) for k in res[name]["members"]])
        if name == "HistGradientBoosting": return Pipeline([("p", pre(feats)), ("m", hgb(**best[3]))]).fit(X(trva), trva[ycol])
        return clone(candidates(feats, full)[name]).fit(X(trva), trva[ycol])
    model = refit(sel); p_te = model.predict(X(te)); test = metrics(te[ycol], p_te)
    log(key, "selected", sel, "TEST", test)
    out = {"target": ycol, "selected": sel, "candidates": res, "test": test, "rows": {"train": len(tr), "validation": len(va), "test": len(te)}}
    # 80% prediction interval by conformalised quantile regression: quantile models are fitted on TRAIN only, the interval is
    # widened by the 80th percentile of the nonconformity scores on the VALIDATION year, and coverage is then checked on the untouched TEST year.
    if key in ("voyage", "tc_cost", "coa"):
        def qfit(a, x): return Pipeline([("p", pre(feats)), ("m", HistGradientBoostingRegressor(loss="quantile", quantile=a, max_iter=300, learning_rate=0.06, max_leaf_nodes=31, random_state=RNG))]).fit(X(x), x[ycol])
        q = {a: qfit(a, tr) for a in (0.1, 0.9)}
        sc = np.maximum(q[0.1].predict(X(va)) - va[ycol].values, va[ycol].values - q[0.9].predict(X(va))); n_c = len(sc); adj = float(np.quantile(sc, min(1.0, np.ceil((n_c + 1) * 0.8) / n_c)))
        lo = np.minimum(q[0.1].predict(X(te)) - adj, p_te); hi = np.maximum(q[0.9].predict(X(te)) + adj, p_te)
        cov = float(np.mean((te[ycol] >= lo) & (te[ycol] <= hi)))
        out["interval"] = {"method": "conformalised quantile regression (calibrated on 2023, checked on 2024)", "nominal": 0.8, "coverage_test": round(cov, 4), "adjust": round(adj, 4), "mean_width": round(float(np.mean(hi - lo)), 3), "calibration_rows": n_c}
        out["_q"] = {"q10": q[0.1], "q90": q[0.9]}
    # historical-rate baselines on the same test rows (fitted on data before the test year only)
    hist = d[d.year <= 2023]; gm = hist[ycol].mean(); rv = hist.groupby(["origin", "port", "vessel_type"])[ycol].mean(); vv = hist.groupby("vessel_type")[ycol].mean()
    b2 = np.array([rv.get((o, p, v), vv.get(v, gm)) for o, p, v in zip(te.origin, te.port, te.vessel_type)])
    out["baselines"] = {"overall mean (2018-2023)": metrics(te[ycol], np.full(len(te), gm)), "route x vessel historical mean (2018-2023)": metrics(te[ycol], b2)}
    out["skill_vs_route_baseline_pct"] = round(float((1 - out["test"]["mae"] / out["baselines"]["route x vessel historical mean (2018-2023)"]["mae"]) * 100), 1)
    rs = np.random.default_rng(RNG); k = min(300, len(te)); ix = rs.choice(len(te), k, replace=False)
    out["scatter"] = {"actual": [round(float(v), 2) for v in te[ycol].values[ix]], "pred": [round(float(v), 2) for v in p_te[ix]], "month": te.month.values[ix].tolist(), "vessel": te.vessel_type.values[ix].tolist()}
    out["_model"] = model; out["_test_df"] = te; out["_feats"] = feats; out["_ycol"] = ycol
    return out

def group_importance(model, feats, ycol, d, n=2500, reps=2):
    sub = d.sample(min(n, len(d)), random_state=RNG); rs = np.random.default_rng(RNG); base = np.sqrt(mean_squared_error(sub[ycol], model.predict(sub[feats])))
    rawcols = [c for c in RAW + ["annual_volume_ratio"] if c in sub.columns]; imp = []
    for key, g in GROUPS.items():
        cols = [c for c in g["cols"] if c in feats]; dl = []
        for _ in range(reps):
            s2 = sub.copy(); perm = rs.permutation(len(s2))
            for c in cols: s2[c] = sub[c].values[perm]
            s2 = add_derived(s2[rawcols]).assign(**{ycol: sub[ycol].values})
            dl.append(np.sqrt(mean_squared_error(sub[ycol], model.predict(s2[feats]))) - base)
        imp.append({"key": key, "label": g["label"], "dataset": g["dataset"], "delta_rmse": round(float(np.mean(dl)), 4)})
    if "annual_volume_ratio" in feats:
        s2 = sub.copy(); s2["annual_volume_ratio"] = rs.permutation(sub.annual_volume_ratio.values); imp.append({"key": "volume", "label": "Contract volume (liftings per year)", "dataset": "Shipment inputs", "delta_rmse": round(float(np.sqrt(mean_squared_error(sub[ycol], model.predict(s2[feats]))) - base), 4)})
    tot = sum(max(i["delta_rmse"], 0) for i in imp) or 1
    for i in imp: i["importance"] = round(max(i["delta_rmse"], 0) / tot, 4)
    return sorted(imp, key=lambda i: -i["importance"])

def fit_risk(df):
    tr, va, te, trva = df[df.year <= 2022], df[df.year == 2023], df[df.year == 2024], df[df.year <= 2023]
    def clf(): return Pipeline([("p", pre(FEATURES)), ("m", HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, early_stopping=True, random_state=RNG))])
    c = clf().fit(tr[FEATURES], tr.delayed); iso = IsotonicRegression(out_of_bounds="clip").fit(c.predict_proba(va[FEATURES])[:, 1], va.delayed)
    risk = CalibratedRisk(c, iso); pr = risk.predict_proba_pos(te[FEATURES])
    m = {"auc": round(float(roc_auc_score(te.delayed, pr)), 4), "brier": round(float(brier_score_loss(te.delayed, pr)), 4), "accuracy": round(float(accuracy_score(te.delayed, pr > 0.5)), 4), "f1": round(float(f1_score(te.delayed, pr > 0.5)), 4), "base_rate": round(float(te.delayed.mean()), 4)}
    bins = np.linspace(0, 1, 11); idx = np.digitize(pr, bins) - 1; rel = []
    for b in range(10):
        mk = idx == b
        if mk.sum() >= 30: rel.append({"pred": round(float(pr[mk].mean()), 3), "actual": round(float(te.delayed.values[mk].mean()), 3), "n": int(mk.sum())})
    log("risk", m); return risk, m, rel

def forecast_block():
    """Monthly benchmark-rate forecast (Dataset 6) 1-6 months ahead, backtested against naive baselines."""
    m = pd.read_csv(PATHS["d6"]).sort_values("month").reset_index(drop=True); y = m.avg_freight_rate_usd_t.values; n = len(m); H = 6
    def feats(i, h):  # information up to month i, predicting month i+h
        tm = (int(m.month[min(i + h, n - 1)][5:7]) if i + h < n else ((int(m.month[i][5:7]) + h - 1) % 12) + 1)
        return [y[i], y[i - 1], y[i - 2], y[i] - y[i - 3], m.bdi_avg[i], m.bdi_avg[i] / m.bdi_avg[i - 1], m.usd_inr_avg[i], m.energy_index[i], np.sin(2 * np.pi * tm / 12), np.cos(2 * np.pi * tm / 12)]
    models = {"Ridge": lambda: Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=30.0))]), "GradientBoosting": lambda: GradientBoostingRegressor(n_estimators=150, max_depth=2, learning_rate=0.05, subsample=0.8, random_state=RNG)}
    start = 36; back = {k: {h: [] for h in range(1, H + 1)} for k in list(models) + ["Blend (GB shrunk 50%)", "Seasonal naive", "Last value"]}; truth = {h: [] for h in range(1, H + 1)}
    for h in range(1, H + 1):
        for t in range(start, n - h):
            Xtr = np.array([feats(i, h) for i in range(3, t - h + 1)]); ytr = np.array([y[i + h] - y[i] for i in range(3, t - h + 1)])   # models learn the CHANGE from the last observed month
            truth[h].append(y[t + h])
            for k, mk in models.items(): back[k][h].append(float(y[t] + mk().fit(Xtr, ytr).predict(np.array([feats(t, h)]))[0]))
            back["Blend (GB shrunk 50%)"][h].append(0.5 * back["GradientBoosting"][h][-1] + 0.5 * float(y[t]))
            back["Seasonal naive"][h].append(float(y[t + h - 12]) if t + h - 12 >= 0 else float(y[t])); back["Last value"][h].append(float(y[t]))
    res = {}
    for k in back:
        mae = []; mape = []
        for h in range(1, H + 1):
            a = np.array(truth[h]); p = np.array(back[k][h]); mae.append(float(np.mean(np.abs(a - p)))); mape.append(float(np.mean(np.abs(a - p) / a) * 100))
        res[k] = {"mae_by_horizon": [round(v, 3) for v in mae], "mape_by_horizon": [round(v, 2) for v in mape], "mae": round(float(np.mean(mae)), 3), "mape": round(float(np.mean(mape)), 2)}
    best = min(res, key=lambda k: res[k]["mae"]); baseline_beaten = best not in ("Last value", "Seasonal naive")
    fc = []; last = n - 1; ds = [(m.month[last], float(y[last]))]
    resid = {h: np.array(truth[h]) - np.array(back[best][h]) for h in range(1, H + 1)}
    fit_key = "GradientBoosting" if best.startswith("Blend") else best
    for h in range(1, H + 1):
        Xtr = np.array([feats(i, h) for i in range(3, n - h)]); ytr = np.array([y[i + h] - y[i] for i in range(3, n - h)]); p = float(y[last]) if best == "Last value" else (float(y[last - 11 + h - 1]) if best == "Seasonal naive" else None)
        if p is None:
            mdl = models[fit_key]().fit(Xtr, ytr); p = float(y[last] + mdl.predict(np.array([feats(last, h)]))[0]); p = 0.5 * p + 0.5 * float(y[last]) if best.startswith("Blend") else p
        lo, hi = np.quantile(resid[h], [0.1, 0.9]); yr, mo = int(m.month[last][:4]), int(m.month[last][5:7]) + h
        yr += (mo - 1) // 12; mo = (mo - 1) % 12 + 1; fc.append({"month": "%d-%02d" % (yr, mo), "forecast": round(p, 2), "low": round(p + float(lo), 2), "high": round(p + float(hi), 2)})
    first_bt = start; bt = [{"month": m.month[t + 1], "actual": round(float(y[t + 1]), 2), "pred": round(back[best][1][t - start], 2)} for t in range(start, n - 1)]
    log("forecast best", best, {k: res[k]["mae"] for k in res})
    return {"target": "Monthly average freight rate (USD/t), Dataset 6", "best": best, "models": res, "forecast": fc, "history": [{"month": m.month[i], "rate": round(float(y[i]), 2)} for i in range(n)], "backtest_1m": bt, "interval": "80% from backtest residuals", "horizons": H, "best_beats_last_value": bool(baseline_beaten), "note": "Models predict the change from the last observed month and are compared with two naive baselines on a rolling-origin backtest."}

def eda_block(df):
    d = df.copy(); d["mo"] = d.month.str[5:7].astype(int); d["port_wait_days"] = d["port_wait_days"]
    mon = d.groupby("month").agg(v=("freight_rate_usd_t", "mean"), t=("tc_cost_usd_t", "mean"), c=("coa_rate_usd_t", "mean")).reset_index()
    si = d.groupby("mo").agg(v=("freight_rate_usd_t", "mean"), t=("tc_cost_usd_t", "mean"), dl=("delayed", "mean"), fx=("fixture_days", "mean"), tr=("transit_days", "mean"))
    bdi_b = pd.cut(d.bdi, [0, 600, 900, 1300, 1800, 2500, 3500, 6000]); gb = d.groupby(bdi_b, observed=True).agg(v=("freight_rate_usd_t", "mean"), t=("tc_cost_usd_t", "mean"), n=("bdi", "size")).reset_index()
    hist, edges = np.histogram(d.freight_rate_usd_t.clip(d.freight_rate_usd_t.quantile(.01), d.freight_rate_usd_t.quantile(.99)), bins=14)
    vc = d.groupby("vessel_type").agg(v=("freight_rate_usd_t", "mean"), t=("tc_cost_usd_t", "mean"), c=("coa_rate_usd_t", "mean"), fx=("fixture_days", "mean"), dl=("delayed", "mean"), n=("bdi", "size")).reindex(["Handysize", "Supramax", "Panamax", "Capesize"])
    d["tc_wins"] = (d.tc_cost_usd_t < d.freight_rate_usd_t).astype(int)
    num = d[[c for c in FEATURES if c not in CAT] + ["annual_volume_ratio"]].copy(); corr = num.corrwith(d.freight_rate_usd_t).drop("annual_volume_ratio").sort_values(key=abs, ascending=False)
    port = d.groupby("port").agg(dl=("delayed", "mean"), w=("port_wait_days", "mean"), u=("port_util_pct", "mean"), n=("bdi", "size")).reset_index()
    return {"rows": int(len(d)), "rate_hist": {"labels": ["$%d" % round(e) for e in edges[:-1]], "counts": hist.tolist()},
            "monthly_rate": {"labels": mon.month.tolist(), "voyage": mon.v.round(2).tolist(), "time_charter": mon.t.round(2).tolist(), "coa": mon.c.round(2).tolist()},
            "season": {"labels": MONTHS, "voyage": si.v.round(2).tolist(), "time_charter": si.t.round(2).tolist(), "delay_pct": (si.dl * 100).round(1).tolist(), "fixture_days": si.fx.round(2).tolist(), "transit_days": si.tr.round(2).tolist()},
            "bdi_vs_rate": {"labels": [str(i) for i in gb.bdi], "voyage": gb.v.round(2).tolist(), "time_charter": gb.t.round(2).tolist(), "n": gb.n.tolist()},
            "vessel_charter": {"vessels": vc.index.tolist(), "voyage": vc.v.round(2).tolist(), "time_charter": vc.t.round(2).tolist(), "coa": vc.c.round(2).tolist(), "fixture_days": vc.fx.round(2).tolist(), "delay_pct": (vc.dl * 100).round(1).tolist(), "n": vc.n.tolist()},
            "correlation": [{"feature": k, "corr": round(float(v), 3)} for k, v in corr.head(12).items()],
            "tc_win_by_month": {"labels": MONTHS, "values": (d.groupby("mo").tc_wins.mean() * 100).round(1).tolist()},
            "tc_win_by_vessel": {"labels": vc.index.tolist(), "values": (d.groupby("vessel_type").tc_wins.mean().reindex(vc.index) * 100).round(1).tolist()},
            "ports": [{"port": r.port, "delay_pct": round(r.dl * 100, 1), "wait_days": round(r.w, 2), "util_pct": round(r.u, 1), "n": int(r.n)} for r in port.itertuples()],
            "missing_values": int(df.isna().sum().sum()), "duplicates": int(df.duplicated().sum())}

def build_frame(allow):
    """Validated, leakage-free training frame: bulk-carrier shipments joined to market data observed BEFORE the shipment month."""
    rep = validate(PATHS, os.path.join(D, "DATA_MANIFEST.json"))
    os.makedirs(ART, exist_ok=True); json.dump(rep, open(os.path.join(ART, "validation_report.json"), "w"), indent=1)
    if not rep["passed"]: raise SystemExit("Data validation FAILED:\n  - " + "\n  - ".join(rep["errors"]))
    if rep["provenance"] != "real" and not allow:
        raise SystemExit("Training stopped: the dataset manifest marks the data as '%s', not real observations.\nSupply real files (see Datasets for FreightX/README_SCHEMA.md) or, for a DEMONSTRATION build only, run with --allow-synthetic." % rep["provenance"])
    ship = pd.read_csv(PATHS["ship"]); n0 = len(ship); ship = ship[ship.transport_mode == MODES[0]].copy()      # dry-bulk model: bulk carriers only
    fr = add_derived(merge_context(ship, load_tables(PATHS))); fr["year"] = fr.month.str[:4].astype(int)
    before = len(fr); fr = fr.dropna(subset=[c for c in RAW if c in fr.columns]).reset_index(drop=True)
    log("validation passed (%d checks); bulk-carrier rows %d of %d; dropped %d rows without lagged market data" % (len(rep["checks"]), before, n0, before - len(fr)))
    return fr, rep, {"rows_in_file": n0, "bulk_rows": before, "rows_used": len(fr), "dropped_no_lagged_data": before - len(fr)}

def pairwise_quality(model, te):
    """Recommendation-quality proxy, separate from accuracy: among 2024 shipments with the same origin, port, cargo and month but different
    vessel classes, how often does the model order the realised freight rates correctly? Counterfactual regret cannot be measured on observed data."""
    te = te.copy(); te["pred"] = model.predict(te[FEATURES]); agree = tot = 0; rs = np.random.default_rng(RNG)
    for _, g in te.groupby(["origin", "port", "cargo_type", "month"]):
        if g.vessel_type.nunique() < 2 or len(g) > 400: continue
        g = g.sample(min(len(g), 12), random_state=RNG); a, p, v = g.freight_rate_usd_t.values, g.pred.values, g.vessel_type.values
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                if v[i] != v[j] and abs(a[i] - a[j]) > 0.5: tot += 1; agree += int((a[i] > a[j]) == (p[i] > p[j]))
    return {"pairs": tot, "concordance": round(agree / tot, 4) if tot else None, "definition": "share of different-vessel-class shipment pairs (same route, cargo, month) whose realised rate order the model predicts correctly"}

def main():
    import sys
    allow = "--allow-synthetic" in sys.argv or os.environ.get("ALLOW_SYNTHETIC") == "1"
    t0 = time.time(); os.makedirs(ART, exist_ok=True)
    df, vrep, fmeta = build_frame(allow)
    log("rows", len(df), "train", int((df.year <= 2022).sum()), "val", int((df.year == 2023).sum()), "test", int((df.year == 2024).sum()))
    R = {}
    for key in ("voyage", "tc_cost", "tc_hire", "coa", "transit", "fixture"): R[key] = fit_regressor(key, df, full=(key == "voyage"))
    risk, risk_m, rel = fit_risk(df)
    models = {"risk": risk}; summary = {}
    for key, r in R.items():
        models[key] = r["_model"]
        if "_q" in r: models[key + "_q10"], models[key + "_q90"] = r["_q"]["q10"], r["_q"]["q90"]
        summary[key] = {k: v for k, v in r.items() if not k.startswith("_")}; summary[key]["feature_importance"] = group_importance(r["_model"], r["_feats"], r["_ycol"], df, n=4000 if key == "voyage" else 1800)
    summary["risk"] = {"target": "delayed", "selected": "HistGradientBoosting + isotonic calibration", "test": risk_m, "reliability": rel}
    quality = pairwise_quality(R["voyage"]["_model"], R["voyage"]["_test_df"]); log("recommendation quality", quality)
    ranges = {c: [round(float(df[c].quantile(0.005)), 4), round(float(df[c].quantile(0.995)), 4)] for c in NUM_RAW if c not in ("month_sin", "month_cos", "is_cyclone", "is_monsoon")}
    fc = forecast_block(); eda = eda_block(df)
    joblib.dump(models, os.path.join(ART, MODEL_FILE), compress=3)
    df[RAW + ["annual_volume_ratio"]].sample(48, random_state=RNG).to_csv(os.path.join(ART, "background_sample.csv"), index=False)
    v = summary["voyage"]; version = "v2.1-" + dt.date.today().strftime("%Y%m%d"); prov = vrep["provenance"]
    card = {"name": "FreightX Charter Intelligence Models", "version": version, "selected_model": v["selected"], "algorithm": v["selected"], "target": "Freight rate under a voyage charter (USD per tonne)",
            "trained_at": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), "sklearn_version": sklearn.__version__, "data_provenance": prov, "verified_real_data": prov == "real",
            "training_file": os.path.basename(PATHS["ship"]), "rows": {"total": len(df), **v["rows"]}, "period": "2018-03 to 2024-12 (first months lost to publication lags)",
            "scope": "Dry-bulk shipments by bulk carrier to East Coast of India ports. Container and multimodal freight are NOT modelled.", "feature_lags_months": LAGS,
            "split": "Chronological: train 2018-2022, validation 2023, test 2024 (point models refit on train+validation; interval calibrated on 2023, checked on 2024)",
            "candidates": v["candidates"], "test_metrics": v["test"], "interval": v["interval"], "intervals": {k: summary[k]["interval"] for k in ("voyage", "tc_cost", "coa")},
            "baselines": {k: summary[k]["baselines"] for k in ("voyage", "tc_cost", "coa", "transit", "fixture")}, "skill_vs_baseline_pct": {k: summary[k]["skill_vs_route_baseline_pct"] for k in ("voyage", "tc_cost", "coa", "transit", "fixture")},
            "recommendation_quality": quality, "transit_metrics": {"test": summary["transit"]["test"]}, "risk_metrics": risk_m, "fixture_metrics": {"test": summary["fixture"]["test"]},
            "feature_importance": v["feature_importance"], "importance_basis": "Grouped permutation importance on a random sample of shipments across the training period",
            "features": FEATURES, "coa_features": COA_FEATURES, "raw_features": RAW, "training_ranges": ranges, "data_prep": fmeta, "validation_summary": {"passed": vrep["passed"], "checks": len(vrep["checks"]), "warnings": vrep["warnings"]},
            "groups": {k: {"label": g["label"], "dataset": g["dataset"], "cols": g["cols"]} for k, g in GROUPS.items()},
            "models": {k: {"target": s["target"], "selected": s["selected"], "test": s["test"]} for k, s in summary.items()}, "model_file": MODEL_FILE, "training_seconds": round(time.time() - t0)}
    json.dump(card, open(os.path.join(ART, "model_card.json"), "w"), indent=2)
    ds = {"generated_at": card["trained_at"], "provenance": prov, "version": version, "eda": eda, "models": summary, "forecast": fc, "validation": {k: vrep[k] for k in ("passed", "provenance", "warnings", "checks", "rows")}, "data_prep": fmeta,
          "pipeline": {"datasets": ["Dataset 1: UN Comtrade", "Dataset 2: World Bank", "Dataset 3: Baltic Dry Index", "Dataset 4: USD/INR", "Dataset 5: Indian port traffic", "Dataset 6: integrated base"], "features": len(FEATURES), "split": card["split"], "lags": LAGS}}
    json.dump(ds, open(os.path.join(ART, "ds_report.json"), "w"))
    log("saved", version, "provenance", prov, "in", card["training_seconds"], "s")

if __name__ == "__main__":
    main()
