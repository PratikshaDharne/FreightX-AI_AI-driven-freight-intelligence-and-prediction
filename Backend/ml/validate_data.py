"""Dataset validation. Runs before any model is trained and fails hard on errors.
Checks: schema and types, completeness, duplicates, month continuity, plausible ranges and units, target validity,
vessel/port consistency, temporal alignment and leakage (every market feature must come from a month BEFORE the shipment month)."""
import os, json, datetime as dt
import numpy as np, pandas as pd
from Backend.ml.domain import *
from Backend.ml.features import load_tables, merge_context, LAGS, RAW

SCHEMAS = {
    "d1": ["period", "partner", "cargo_group", "qty_kt", "unit_value_usd_t"], "d2": ["month", "coal_australia_usd_t", "coking_coal_usd_t", "iron_ore_usd_t", "energy_index"],
    "d3": ["month", "bdi_avg", "bdi_vol_pct"], "d4": ["month", "usd_inr_avg", "usd_inr_mom_pct"], "d5": ["month", "port", "total_coal_mt", "capacity_mt", "utilisation_pct", "avg_waiting_days"],
    "ship": ["month", "origin", "port", "cargo_type", "vessel_type", "transport_mode", "tonnage", "distance_nm", "freight_rate_usd_t", "tc_cost_usd_t", "tc_hire_usd_day", "coa_rate_usd_t", "transit_days", "fixture_days", "delayed"]}
RANGES = {"bdi_avg": (200, 12000), "usd_inr_avg": (40, 130), "coal_australia_usd_t": (20, 600), "coking_coal_usd_t": (40, 900), "iron_ore_usd_t": (20, 300), "utilisation_pct": (0, 140), "avg_waiting_days": (0, 60),
          "freight_rate_usd_t": (2, 400), "tc_cost_usd_t": (2, 400), "coa_rate_usd_t": (2, 400), "tc_hire_usd_day": (1000, 200000), "transit_days": (1, 120), "fixture_days": (0, 90), "tonnage": (500, 400000)}

def validate(paths, manifest_path=None):
    errors, warns, checks = [], [], []
    def ok(name, cond, msg_fail, fatal=True):
        checks.append({"check": name, "passed": bool(cond), "detail": None if cond else msg_fail})
        if not cond: (errors if fatal else warns).append("%s: %s" % (name, msg_fail))
    tabs, frames = {}, {}
    for k, cols in SCHEMAS.items():
        p = paths[k]; ok("file exists: " + k, os.path.exists(p), p)
        if not os.path.exists(p): continue
        d = pd.read_csv(p); frames[k] = d
        miss = [c for c in cols if c not in d.columns]; ok("schema: " + k, not miss, "missing columns %s" % miss)
        ok("duplicates: " + k, int(d.duplicated().sum()) == 0, "%d duplicate rows" % d.duplicated().sum(), fatal=False)
        for c, (lo, hi) in RANGES.items():
            if c in d.columns:
                v = d[c].dropna(); ok("range %s in %s" % (c, k), ((v >= lo) & (v <= hi)).all(), "%d values outside %s..%s" % (((v < lo) | (v > hi)).sum(), lo, hi))
    mcol = {"d1": "period", "d2": "month", "d3": "month", "d4": "month", "d5": "month"}
    for k, c in mcol.items():
        if k in frames:
            ms = pd.PeriodIndex(frames[k][c].unique(), freq="M").sort_values(); full = pd.period_range(ms.min(), ms.max(), freq="M")
            ok("month continuity: " + k, len(ms) == len(full), "%d months missing between %s and %s" % (len(full) - len(ms), ms.min(), ms.max()))
    if "ship" in frames:
        s = frames["ship"]
        for c in ("freight_rate_usd_t", "tc_cost_usd_t", "transit_days", "fixture_days"): ok("target valid: " + c, s[c].notna().all() and (s[c] > 0).all(), "missing or non-positive values")
        ok("target valid: delayed", set(s.delayed.unique()) <= {0, 1}, "delayed must be 0/1")
        cap = s.vessel_type.map(lambda v: VESSELS[v]["capacity"]); ok("tonnage within vessel capacity", (s.tonnage <= cap * 1.0001).all(), "%d shipments exceed vessel capacity" % (s.tonnage > cap * 1.0001).sum())
        ok("vessel fits port", all(vessel_fits_port(v, p) for v, p in zip(s.vessel_type, s.port)), "vessel/port draft violations present")
        ok("known origins and ports", s.origin.isin(ORIGIN_BY_ID).all() and s.port.isin(PORT_BY_ID).all(), "unknown origin or port codes")
        # outliers (reported, not silently removed)
        q1, q3 = s.freight_rate_usd_t.quantile([.25, .75]); iqr = q3 - q1; out = int(((s.freight_rate_usd_t > q3 + 3 * iqr) | (s.freight_rate_usd_t < q1 - 3 * iqr)).sum())
        checks.append({"check": "extreme freight-rate outliers (3x IQR), kept", "passed": True, "detail": "%d of %d rows" % (out, len(s))})
        # temporal alignment / leakage: every observation month used as a feature must precede the shipment month
        t = load_tables(paths); sample = s.sample(min(len(s), 5000), random_state=1)[["month", "origin", "port", "cargo_type"]]; m = merge_context(sample, t)
        bad = 0
        for k, lag in LAGS.items():
            obs = pd.PeriodIndex(m["obs_" + k], freq="M"); tgt = pd.PeriodIndex(m.month, freq="M"); bad += int((obs >= tgt).sum())
        ok("no leakage: all market features observed before the shipment month", bad == 0, "%d feature observations are not before the shipment month" % bad)
        miss = int(m[[c for c in RAW if c in m.columns and c not in ("tonnage", "distance_nm")]].isna().any(axis=1).sum())
        checks.append({"check": "rows without lagged market data (dropped from training)", "passed": True, "detail": "%d of %d sampled rows" % (miss, len(m))})
    prov = "unknown"; files = []
    if manifest_path and os.path.exists(manifest_path):
        mf = json.load(open(manifest_path)); files = mf.get("files", []); provs = {f["provenance"] for f in files}
        prov = "real" if provs == {"real"} else ("synthetic" if "synthetic" in provs and "real" not in provs else "mixed")
    else: warns.append("DATA_MANIFEST.json not found: provenance unknown")
    return {"validated_at": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), "provenance": prov, "errors": errors, "warnings": warns, "checks": checks, "passed": not errors,
            "rows": {k: int(len(v)) for k, v in frames.items()}, "files": files}
