"""Feature engineering: merges the six dataset sources into one model-ready frame, using ONLY information that
would have been available at the forecast cutoff (the start of the shipment month).

Publication lags (months before the shipment month) used for every source:
  Dataset 3  Baltic Dry Index   lag 1   last full month's average, volatility and momentum
  Dataset 4  USD/INR            lag 1   last full month's average and change
  Dataset 2  World Bank prices  lag 1   last full month's benchmark price, change and energy index
  Dataset 5  Indian port stats  lag 1   last full month's traffic, utilisation and waiting days
  Dataset 1  UN Comtrade        lag 2   trade statistics are published about two months late
At prediction time for a month beyond the data, the latest observation is carried forward and labelled as stale.
Season flags (cyclone / monsoon / month) describe the target month and are known in advance.
"""
import numpy as np, pandas as pd
from Backend.ml.domain import *

LAGS = {"d3": 1, "d4": 1, "d2": 1, "d5": 1, "d1": 2}
# raw inputs (what the user / datasets provide)
NUM_RAW = ["distance_nm", "tonnage", "month_sin", "month_cos", "is_cyclone", "is_monsoon", "bdi", "bdi_vol", "bdi_mom", "bdi_trend3", "usd_inr", "usd_inr_mom", "wb_price", "wb_price_mom", "wb_trend3", "wb_energy_index", "energy_trend3",
           "port_traffic_mt", "port_util_pct", "port_wait_days", "comtrade_flow_kt", "comtrade_unit_value"]
CAT = ["origin", "port", "cargo_type", "vessel_type"]
RAW = NUM_RAW + CAT
# derived from raw inputs and known vessel specifications (all computable at the forecast cutoff)
DERIVED = ["v_capacity", "v_speed", "v_burn", "v_hire", "sea_days", "utilisation", "hire_proxy", "fuel_proxy", "hire_days_per_t"]
FEATURES = NUM_RAW + DERIVED + CAT
COA_FEATURES = FEATURES + ["annual_volume_ratio"]
TARGETS = {  # model name -> (target column, feature list)
    "voyage": ("freight_rate_usd_t", FEATURES), "tc_hire": ("tc_hire_usd_day", FEATURES), "tc_cost": ("tc_cost_usd_t", FEATURES),
    "coa": ("coa_rate_usd_t", COA_FEATURES), "transit": ("transit_days", FEATURES), "fixture": ("fixture_days", FEATURES), "risk": ("delayed", FEATURES)}

# feature groups for explainability (exact Shapley over RAW columns; derived columns are recomputed for every coalition)
GROUPS = {
    "wb": {"label": "Global Price Benchmark", "dataset": "Dataset 2 (World Bank)", "cols": ["wb_price", "wb_price_mom", "wb_trend3", "wb_energy_index", "energy_trend3"]},
    "bdi": {"label": "Baltic Dry Index Market Volatility", "dataset": "Dataset 3 (Baltic Exchange)", "cols": ["bdi", "bdi_vol", "bdi_mom", "bdi_trend3"]},
    "fx": {"label": "Currency Fluctuation USD/INR", "dataset": "Dataset 4 (RBI/EXINUS)", "cols": ["usd_inr", "usd_inr_mom"]},
    "port": {"label": "Port Congestion / Traffic Volume", "dataset": "Dataset 5 (Major ports)", "cols": ["port_traffic_mt", "port_util_pct", "port_wait_days"]},
    "trade": {"label": "Bilateral Trade Flow", "dataset": "Dataset 1 (UN Comtrade)", "cols": ["comtrade_flow_kt", "comtrade_unit_value"]},
    "route": {"label": "Route Distance", "dataset": "Route table", "cols": ["distance_nm", "origin", "port"]},
    "cargo": {"label": "Cargo and Vessel Class", "dataset": "Shipment inputs", "cols": ["cargo_type", "vessel_type"]},
    "size": {"label": "Shipment Size and Season", "dataset": "Shipment inputs", "cols": ["tonnage", "month_sin", "month_cos", "is_cyclone", "is_monsoon"]},
}
CARGO_GROUP = {"Thermal coal": "thermal", "Coking coal": "coking", "Other dry bulk": "thermal"}
WB_COL = {"Thermal coal": "coal_australia_usd_t", "Coking coal": "coking_coal_usd_t", "Other dry bulk": "iron_ore_usd_t"}


def lag_month(month, k):
    return (pd.PeriodIndex(pd.Series(month), freq="M") - k).astype(str).tolist() if not isinstance(month, str) else str(pd.Period(month, "M") - k)


def load_tables(paths):
    d1 = pd.read_csv(paths["d1"]); d2 = pd.read_csv(paths["d2"]); d3 = pd.read_csv(paths["d3"]); d4 = pd.read_csv(paths["d4"]); d5 = pd.read_csv(paths["d5"])
    d3["bdi"] = d3["bdi_avg"]; d3["bdi_vol"] = d3["bdi_vol_pct"]; d3["bdi_mom"] = (d3["bdi_avg"].pct_change() * 100).fillna(0).round(3)
    d3["bdi_trend3"] = ((d3["bdi_avg"] / d3["bdi_avg"].rolling(3, min_periods=1).mean() - 1) * 100).round(3)   # level vs its trailing 3-month mean (uses only past months)
    d4 = d4.rename(columns={"usd_inr_avg": "usd_inr", "usd_inr_mom_pct": "usd_inr_mom"})
    d2 = d2.copy()
    for c in WB_COL.values():
        d2[c + "_mom"] = (d2[c].pct_change() * 100).fillna(0).round(3); d2[c + "_trend3"] = ((d2[c] / d2[c].rolling(3, min_periods=1).mean() - 1) * 100).round(3)
    d2["energy_trend3"] = ((d2["energy_index"] / d2["energy_index"].rolling(3, min_periods=1).mean() - 1) * 100).round(3)
    d1 = d1.rename(columns={"period": "month", "partner": "origin", "qty_kt": "comtrade_flow_kt", "unit_value_usd_t": "comtrade_unit_value"})
    d5 = d5.rename(columns={"total_coal_mt": "port_traffic_mt", "utilisation_pct": "port_util_pct", "avg_waiting_days": "port_wait_days"})
    return {"d1": d1, "d2": d2, "d3": d3[["month", "bdi", "bdi_vol", "bdi_mom", "bdi_trend3"]], "d4": d4[["month", "usd_inr", "usd_inr_mom"]], "d5": d5}


def _join(df, tab, key_cols, lag, cols):
    t = tab[key_cols + cols].copy(); t = t.rename(columns={"month": "_obs"})
    x = df.copy(); x["_obs"] = lag_month(x["month"], lag) if len(x) else []
    return x.merge(t, on=["_obs"] + [c for c in key_cols if c != "month"], how="left").rename(columns={"_obs": "_obs_" + cols[0]})


def merge_context(df, tabs, lags=None):
    """df needs: month (YYYY-MM), origin, port, cargo_type. lags: dict of publication lags (0 = contemporaneous, used only
    by the data simulator for the true cost process; forecasting always uses LAGS)."""
    lags = lags or LAGS; df = df.copy().reset_index(drop=True)
    L = lambda k: lag_month(df["month"], lags[k])
    for k, tab, cols in (("d3", tabs["d3"], ["bdi", "bdi_vol", "bdi_mom", "bdi_trend3"]), ("d4", tabs["d4"], ["usd_inr", "usd_inr_mom"])):
        t = tab.set_index("month"); obs = L(k)
        for c in cols: df[c] = [t[c].get(m, np.nan) for m in obs]
        df["obs_" + k] = obs
    idx = tabs["d2"].set_index("month"); obs = L("d2")
    df["wb_price"] = [idx[WB_COL[c]].get(m, np.nan) for m, c in zip(obs, df.cargo_type)]
    df["wb_price_mom"] = [idx[WB_COL[c] + "_mom"].get(m, np.nan) for m, c in zip(obs, df.cargo_type)]
    df["wb_trend3"] = [idx[WB_COL[c] + "_trend3"].get(m, np.nan) for m, c in zip(obs, df.cargo_type)]
    df["wb_energy_index"] = [idx["energy_index"].get(m, np.nan) for m in obs]; df["energy_trend3"] = [idx["energy_trend3"].get(m, np.nan) for m in obs]; df["obs_d2"] = obs
    d5 = tabs["d5"].set_index(["month", "port"]); obs = L("d5")
    for c in ("port_traffic_mt", "port_util_pct", "port_wait_days"): df[c] = [d5[c].get((m, p), np.nan) for m, p in zip(obs, df.port)]
    df["obs_d5"] = obs
    d1 = tabs["d1"].set_index(["month", "origin", "cargo_group"]); obs = L("d1")
    for c in ("comtrade_flow_kt", "comtrade_unit_value"): df[c] = [d1[c].get((m, o, CARGO_GROUP[cg]), np.nan) for m, o, cg in zip(obs, df.origin, df.cargo_type)]
    df["obs_d1"] = obs
    mo = pd.to_datetime(df.month + "-01").dt.month
    df["month_sin"] = np.sin(2 * np.pi * mo / 12); df["month_cos"] = np.cos(2 * np.pi * mo / 12)
    df["is_cyclone"] = mo.isin(CYCLONE).astype(float); df["is_monsoon"] = mo.isin(MONSOON).astype(float)
    return df


def add_derived(df):
    """Adds vessel-spec and physics-based features. Pure function of raw columns, so it can be recomputed inside the explainer."""
    d = df.copy()
    sp = d.vessel_type.map(lambda v: VESSELS[v]["speed"]).astype(float); cap = d.vessel_type.map(lambda v: VESSELS[v]["capacity"]).astype(float)
    d["v_capacity"] = cap; d["v_speed"] = sp; d["v_burn"] = d.vessel_type.map(lambda v: VESSELS[v]["burn"]).astype(float); d["v_hire"] = d.vessel_type.map(lambda v: VESSELS[v]["hire"]).astype(float)
    d["sea_days"] = d.distance_nm / (sp * 24); d["utilisation"] = d.tonnage / cap
    d["hire_proxy"] = d.v_hire * d.bdi                                   # vessel-size-weighted market level
    d["fuel_proxy"] = d.v_burn * d.wb_energy_index * d.sea_days / d.tonnage   # bunker burn x energy price per tonne carried
    d["hire_days_per_t"] = d.v_hire * d.sea_days / d.tonnage                 # hire exposure per tonne of cargo
    return d
