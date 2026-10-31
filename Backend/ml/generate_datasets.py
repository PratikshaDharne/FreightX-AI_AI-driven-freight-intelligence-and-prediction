"""Generates the SYNTHETIC multi-source datasets (2018-2024) used to train and run FreightX AI.

The six dataset folders mirror the project structure:
  DATASET1 UN Comtrade  | DATASET2 World Bank prices | DATASET3 Baltic Dry Index
  DATASET4 USD/INR      | DATASET5 India major ports | DATASET6 integrated forecasting base
Plus a large shipment-level table (shipments_training_synthetic.csv) that the models learn from.
All values are simulated (seeded, reproducible). To use real data instead, replace the CSV files
keeping the same column names (see Datasets for FreightX/README_SCHEMA.md) and run train_model.py.

Run:  python -m Backend.ml.generate_datasets
"""
import os, numpy as np, pandas as pd
from Backend.ml.domain import *

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "Datasets for FreightX")
PATHS = {
    "d1": os.path.join(D, "Dataset UN Comtrade", "comtrade_india_coal_imports_monthly_2018_2024.csv"),
    "d2": os.path.join(D, "DATASET2_worldbank prices", "worldbank_commodity_prices_monthly_2018_2024.csv"),
    "d3d": os.path.join(D, "DATASET3_baltic_dry_index", "bdi_daily_2018_2024.csv"),
    "d3": os.path.join(D, "DATASET3_baltic_dry_index", "bdi_monthly_2018_2024.csv"),
    "d4": os.path.join(D, "DATASET4_usd_inr_monthly_2018_2024", "usd_inr_monthly_2018_2024.csv"),
    "d5": os.path.join(D, "DATASET5_india_major_ports_coal_traffic_2018_2024", "india_major_ports_coal_traffic_monthly_2018_2024.csv"),
    "d6": os.path.join(D, "DATASET6_final_freight_forecasting2018_2024", "master_freight_forecasting_ready_2018_2024.csv"),
    "ship": os.path.join(D, "DATASET6_final_freight_forecasting2018_2024", "shipments_training_synthetic.csv"),
}
N_SHIPMENTS = 50000

def interp(months, anchors, rng, noise):
    xs = np.array([pd.Period(k, "M").ordinal for k in anchors]); ys = np.array(list(anchors.values()), float)
    m = np.array([p.ordinal for p in months]); base = np.interp(m, xs, ys)
    return base * (1 + rng.normal(0, noise, len(m)))

def write_manifest():
    import json, hashlib, datetime as _dt
    files = []
    for k, p in PATHS.items():
        if os.path.exists(p):
            d = pd.read_csv(p); files.append({"key": k, "file": os.path.relpath(p, D), "rows": int(len(d)), "columns": list(d.columns), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()[:16], "provenance": "synthetic", "source": "Backend/ml/generate_datasets.py (seeded simulator)", "coverage": "2018-01 to 2024-12"})
    json.dump({"version": "synthetic-demo-1", "created": _dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), "note": "SIMULATED data. Replace with real observations and set provenance to \"real\" per file after validation.", "files": files}, open(os.path.join(D, "DATA_MANIFEST.json"), "w"), indent=2)

def main(seed=2024):
    rng = np.random.default_rng(seed)
    for p in PATHS.values(): os.makedirs(os.path.dirname(p), exist_ok=True)
    months = pd.period_range(DATA_START, DATA_END, freq="M")
    mstr = [str(m) for m in months]

    # ---- DATASET3: Baltic Dry Index (daily -> monthly) ----
    days = pd.bdate_range("2018-01-01", "2024-12-31")
    anchors = {"2018-01": 1250, "2018-06": 1400, "2018-11": 1150, "2019-02": 650, "2019-09": 2100, "2019-12": 1100, "2020-03": 620,
               "2020-06": 1000, "2020-12": 1300, "2021-05": 3200, "2021-10": 5000, "2022-02": 2000, "2022-07": 1500, "2022-12": 1300,
               "2023-02": 650, "2023-08": 1100, "2023-12": 2100, "2024-04": 1800, "2024-08": 1700, "2024-11": 1250, "2024-12": 1000}
    xs = np.array([pd.Period(k, "D").ordinal if False else pd.Timestamp(k + "-15").value for k in anchors]); ys = np.log(list(anchors.values()))
    t = np.array([d.value for d in days]); base = np.interp(t, xs, ys)
    ar = np.zeros(len(days))
    for i in range(1, len(days)): ar[i] = 0.965 * ar[i - 1] + rng.normal(0, 0.022)
    seas = 0.05 * np.sin((days.dayofyear.values - 60) / 365.25 * 2 * np.pi)
    bdi = np.clip(np.exp(base + ar + seas), 350, 5600).round(0)
    d3d = pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "bdi": bdi.astype(int)})
    d3d.to_csv(PATHS["d3d"], index=False)
    d3d["month"] = days.strftime("%Y-%m")
    g = d3d.groupby("month")["bdi"]
    d3 = pd.DataFrame({"month": g.mean().index, "bdi_avg": g.mean().round(1).values, "bdi_min": g.min().values, "bdi_max": g.max().values,
                       "bdi_end": g.last().values, "bdi_vol_pct": (g.std() / g.mean() * 100).round(2).values})
    d3.to_csv(PATHS["d3"], index=False)

    # ---- DATASET4: USD/INR monthly average ----
    fx_anch = {"2018-01": 63.6, "2018-06": 67.5, "2018-10": 73.6, "2019-03": 69.3, "2019-10": 71.0, "2020-03": 74.0, "2020-05": 75.6,
               "2020-12": 73.7, "2021-06": 74.2, "2021-12": 75.4, "2022-03": 75.9, "2022-10": 82.3, "2023-03": 82.2, "2023-10": 83.2,
               "2024-06": 83.5, "2024-12": 84.8}
    d4 = pd.DataFrame({"month": mstr, "usd_inr_avg": interp(months, fx_anch, rng, 0.0035).round(3)})
    d4["usd_inr_high"] = (d4.usd_inr_avg * (1 + abs(rng.normal(0.004, 0.002, len(d4))))).round(3)
    d4["usd_inr_low"] = (d4.usd_inr_avg * (1 - abs(rng.normal(0.004, 0.002, len(d4))))).round(3)
    d4["usd_inr_mom_pct"] = (d4.usd_inr_avg.pct_change() * 100).round(3).fillna(0)
    d4.to_csv(PATHS["d4"], index=False)

    # ---- DATASET2: World Bank commodity prices (USD/t) ----
    bdi_m = d3.set_index("month")["bdi_avg"].reindex(mstr).values
    coal_anch = {"2018-01": 88, "2018-09": 115, "2019-03": 90, "2019-12": 68, "2020-06": 52, "2020-12": 80, "2021-06": 118, "2021-12": 160,
                 "2022-03": 280, "2022-09": 395, "2023-01": 250, "2023-08": 140, "2024-03": 130, "2024-12": 135}
    coal = interp(months, coal_anch, rng, 0.03) * (1 + 0.02 * (np.log(bdi_m) - np.log(bdi_m).mean()))
    ore_anch = {"2018-01": 75, "2019-07": 115, "2020-06": 100, "2021-05": 200, "2021-12": 115, "2022-12": 112, "2023-12": 130, "2024-12": 100}
    d2 = pd.DataFrame({"month": mstr, "coal_australia_usd_t": coal.round(2), "coal_south_africa_usd_t": (coal * rng.normal(0.97, 0.02, len(coal))).round(2),
                       "coking_coal_usd_t": (coal * 1.9 + 40 + rng.normal(0, 8, len(coal))).round(2),
                       "iron_ore_usd_t": interp(months, ore_anch, rng, 0.03).round(2)})
    d2["energy_index"] = (100 * (d2.coal_australia_usd_t / d2.coal_australia_usd_t.iloc[0]) ** 0.55 * rng.normal(1, 0.015, len(d2))).round(2)
    d2.to_csv(PATHS["d2"], index=False)

    # ---- DATASET5: India major ports coal traffic ----
    rows = []
    covid = lambda m: 0.72 if m in ("2020-04", "2020-05") else 0.88 if m in ("2020-03", "2020-06") else 1.0
    for p in PORTS:
        for i, m in enumerate(months):
            ms, mo = str(m), m.month
            seas = 1 + 0.07 * np.cos((mo - 2) / 12 * 2 * np.pi) - (0.10 if (p["coast"] == "W" and mo in MONSOON) else 0.03 if mo in MONSOON else 0)
            tr = p["base_mt"] * (1.035 ** (i / 12)) * seas * covid(ms) * rng.normal(1, 0.045)
            cap = p["cap_mt"] * (1.02 ** (i / 12))
            util = tr / cap * 100
            wait = 0.7 + 0.28 * max(0, util - 62) + (0.9 if (p["coast"] == "W" and mo in MONSOON) else 0.2 if mo in MONSOON else 0) + rng.gamma(2, 0.18)
            rows.append({"month": ms, "port": p["id"], "coast": p["coast"], "coal_imports_mt": round(tr * 0.78, 3), "coastal_coal_mt": round(tr * 0.22, 3),
                         "total_coal_mt": round(tr, 3), "capacity_mt": round(cap, 3), "utilisation_pct": round(util, 2),
                         "avg_waiting_days": round(wait, 2), "berth_occupancy_pct": round(min(99, util * 0.93 + rng.normal(0, 2)), 1),
                         "vessels_handled": int(tr * 1e6 / rng.normal(52000, 6000))})
    d5 = pd.DataFrame(rows); d5.to_csv(PATHS["d5"], index=False)

    # ---- DATASET1: UN Comtrade (India imports by partner and cargo group) ----
    base_kt = {"Indonesia": 8800, "Australia": 2600, "South Africa": 1750, "Russia": 1250, "USA": 620, "Mozambique": 380}
    prem = {"Indonesia": 0.62, "Australia": 1.05, "South Africa": 0.95, "Russia": 1.0, "USA": 1.15, "Mozambique": 1.1}
    rows = []
    for o, bk in base_kt.items():
        for grp, share in (("thermal", 0.78 if o in ("Indonesia", "South Africa") else 0.45), ("coking", 0.22 if o in ("Indonesia", "South Africa") else 0.55)):
            for i, m in enumerate(months):
                pr = d2.coal_australia_usd_t.iloc[i]
                qty = bk * share * (1.03 ** (i / 12)) * (1 + 0.06 * np.cos((m.month - 1) / 12 * 2 * np.pi)) * (pr / 120) ** -0.25 * rng.normal(1, 0.07)
                uv = (pr * prem[o] * (1.0 if grp == "thermal" else 1.55)) * rng.normal(1, 0.03) + 14
                rows.append({"period": str(m), "reporterISO": "IND", "partner": o, "flowCode": "M", "cargo_group": grp, "hs_code": "2701",
                             "qty_kt": round(qty, 1), "netWgt_kg": int(qty * 1e6), "primaryValue_usd": int(qty * 1e3 * uv), "unit_value_usd_t": round(uv, 2)})
    d1 = pd.DataFrame(rows); d1.to_csv(PATHS["d1"], index=False)

    # ---- shipment-level synthetic table: one row per shipment with the outcome under every charter type ----
    idx = rng.choice(len(months), N_SHIPMENTS)
    tot_w = d1.groupby("partner")["qty_kt"].sum(); ow = (tot_w / tot_w.sum()).reindex([o["id"] for o in ORIGINS]).values
    origin = rng.choice([o["id"] for o in ORIGINS], N_SHIPMENTS, p=ow)
    pw = np.array([p["base_mt"] for p in PORTS]); port = rng.choice([p["id"] for p in PORTS], N_SHIPMENTS, p=pw / pw.sum())
    cargo = rng.choice(CARGO_TYPES, N_SHIPMENTS, p=[0.68, 0.22, 0.10])
    long_haul = np.isin(origin, ["Australia", "USA", "Russia"]); mid = np.isin(origin, ["South Africa"])
    vp = np.where(long_haul[:, None], [0.03, 0.12, 0.35, 0.50], np.where(mid[:, None], [0.06, 0.2, 0.38, 0.36], [0.30, 0.42, 0.22, 0.06]))
    vnames = list(VESSELS)
    vessel = np.array([vnames[rng.choice(4, p=p / p.sum())] for p in vp])
    # a vessel can only be used if the port can take it; otherwise the next smaller type that fits is used
    for i in range(N_SHIPMENTS):
        while not vessel_fits_port(vessel[i], port[i]): vessel[i] = vnames[VESSELS[vessel[i]]["rank"] - 1]
    cap = np.array([VESSELS[v]["capacity"] for v in vessel])
    tonnage = (np.clip(cap * rng.beta(6, 1.6, N_SHIPMENTS), 3000, None) / 500).round() * 500
    mode = rng.choice(MODES, N_SHIPMENTS, p=[0.86, 0.04, 0.10])
    df = pd.DataFrame({"month": np.array(mstr)[idx], "origin": origin, "port": port, "cargo_type": cargo, "vessel_type": vessel, "transport_mode": mode, "tonnage": tonnage})
    df["distance_nm"] = [distance_nm(o, p) for o, p in zip(df.origin, df.port)]
    df["distance_nm"] = (df.distance_nm * rng.normal(1, 0.012, len(df))).round().astype(int)
    from Backend.ml.features import merge_context, load_tables
    df = merge_context(df, load_tables(PATHS), lags={'d1': 0, 'd2': 0, 'd3': 0, 'd4': 0, 'd5': 0})   # true costs depend on the market AT shipment time
    spd = df.vessel_type.map(lambda v: VESSELS[v]["speed"]); burn = df.vessel_type.map(lambda v: VESSELS[v]["burn"]); hf = df.vessel_type.map(lambda v: VESSELS[v]["hire"])
    cap_v = df.vessel_type.map(lambda v: VESSELS[v]["capacity"]); util = df.tonnage / cap_v
    n = len(df); cy, mon = df.is_cyclone.values, df.is_monsoon.values
    sea_days = df.distance_nm / (spd * 24) * rng.normal(1, 0.03, n)
    load_days, disch_days = df.tonnage / 14000, df.tonnage / 12000
    hire = hf * (2600 + 8.6 * df.bdi) * np.exp(rng.normal(0, 0.05, n))               # USD per day
    fuel_price = 330 + 2.2 * df.wb_energy_index
    bunker = burn * fuel_price * 1.5 * sea_days
    port_chg = (210 + 9 * df.port_util_pct / 10) * 1e3 * 83 / df.usd_inr / df.tonnage * (1 + 0.15 * (1 - util))   # USD per tonne
    extras = 0.016 * df.wb_price + 0.9 * np.tanh((df.comtrade_flow_kt - 3000) / 4000)
    hand = df.cargo_type.map(CARGO_FACTOR) * df.transport_mode.map(MODE_FACTOR)
    tight = 1 / (1 + np.exp(-(df.bdi - 1800) / 600))
    # delay process (cyclone season on the east coast, monsoon, congestion, big ship at a small port, river port)
    port_cap = df.port_traffic_mt / (df.port_util_pct / 100)
    z = (-2.6 + 1.0 * (cap_v / 170000) * (4.0 / port_cap) + 0.55 * (df.port_util_pct - 70) / 12 + 0.95 * cy + 0.35 * mon + 0.00009 * df.distance_nm
         + 0.35 * (df.port_wait_days - 2) / 2 + 0.3 * (df.bdi_vol - 5) / 4 + 0.7 * (df.transport_mode != MODES[0]) + 0.45 * (df.port == "Haldia"))
    delayed = rng.random(n) < 1 / (1 + np.exp(-z)); p_delay = 1 / (1 + np.exp(-z))
    delay_extra = np.where(delayed, 2 + rng.gamma(2.0, 1.6, n), rng.uniform(0, 1.2, n))
    # voyage charter: owner pays bunkers and port fees and carries delay risk; price includes an owner margin that grows in a tight market
    p_delay = 1 / (1 + np.exp(-z))
    owner_days = 1.7 * sea_days + load_days + disch_days + df.port_wait_days + p_delay * 5.2     # owner prices expected delay
    base_owner = (hire * owner_days + bunker) / df.tonnage + port_chg
    voyage = (base_owner * (1 + 0.06 + 0.08 * tight) * hand + extras) * (1 + 0.02 * cy + 0.01 * mon) * np.exp(rng.normal(0, 0.055, n))
    # time charter: charterer pays hire for every day (incl. weather and congestion days), bunkers and port fees
    tc_days = 1.75 * sea_days + load_days + disch_days + df.port_wait_days + delay_extra
    hire_tc = hire * (1 + 0.10 * tight)
    tc_cost = ((hire_tc * tc_days + bunker * 1.1) / df.tonnage + port_chg + 0.8) * hand + extras
    tc_cost = tc_cost * np.exp(rng.normal(0, 0.05, n))
    # COA: volume contract; discount grows with the number of liftings but shrinks in a tight market
    ratio = np.clip(np.exp(rng.normal(1.8, 0.8, n)), 1, 30)
    disc = np.clip((0.02 + 0.018 * np.log2(ratio)) * (1 - 0.5 * tight), 0, 0.14)
    coa = voyage * (1 - disc) * np.exp(rng.normal(0, 0.03, n))
    # time to secure a suitable vessel (fixture lead time, days)
    scarce = df.vessel_type.map({"Handysize": 0.6, "Supramax": 0.5, "Panamax": 0.8, "Capesize": 1.2}); extra_v = df.vessel_type.map({"Handysize": 0.3, "Supramax": 0.0, "Panamax": 0.5, "Capesize": 1.6})
    fixture = 3.5 + 5.5 * tight * scarce + 1.4 * cy + 0.7 * mon + df.distance_nm / 6000 + extra_v + rng.gamma(2.0, 0.5, n)
    df["freight_rate_usd_t"] = voyage.round(2); df["freight_total_usd"] = (voyage * df.tonnage).round(0)
    df["tc_hire_usd_day"] = hire_tc.round(0); df["tc_days"] = tc_days.round(1); df["tc_cost_usd_t"] = tc_cost.round(2)
    df["annual_volume_ratio"] = ratio.round(2); df["coa_rate_usd_t"] = coa.round(2); df["fixture_days"] = fixture.round(1)
    df["transit_days"] = (sea_days + load_days + df.port_wait_days + delay_extra).round(1); df["delayed"] = delayed.astype(int)
    keep = ["month", "origin", "port", "cargo_type", "vessel_type", "transport_mode", "tonnage", "distance_nm", "annual_volume_ratio", "freight_rate_usd_t", "freight_total_usd", "tc_hire_usd_day", "tc_days", "tc_cost_usd_t", "coa_rate_usd_t", "fixture_days", "transit_days", "delayed"]
    df[keep].to_csv(PATHS["ship"], index=False)

    # ---- DATASET6: integrated monthly forecasting base ----
    mg = df.groupby("month").agg(avg_freight_rate_usd_t=("freight_rate_usd_t", "mean"), avg_tc_cost_usd_t=("tc_cost_usd_t", "mean"), avg_tc_hire_usd_day=("tc_hire_usd_day", "mean"), shipments=("freight_rate_usd_t", "size"), avg_transit_days=("transit_days", "mean"), delay_rate=("delayed", "mean")).round(3)
    port_m = d5.groupby("month").agg(port_total_coal_mt=("total_coal_mt", "sum"), port_util_avg_pct=("utilisation_pct", "mean"), port_wait_avg_days=("avg_waiting_days", "mean")).round(3)
    com_m = d1.groupby("period").agg(comtrade_qty_kt=("qty_kt", "sum"), comtrade_unit_value_usd_t=("unit_value_usd_t", "mean")).round(2); com_m.index.name = "month"
    master = d3.set_index("month")[["bdi_avg", "bdi_vol_pct"]].join(d4.set_index("month")[["usd_inr_avg"]]).join(d2.set_index("month")[["coal_australia_usd_t", "coking_coal_usd_t", "iron_ore_usd_t", "energy_index"]]).join(port_m).join(com_m).join(mg)
    master.reset_index().to_csv(PATHS["d6"], index=False)
    write_manifest()
    print("datasets written:", {k: os.path.getsize(v) // 1024 for k, v in PATHS.items()}, "KB; shipments:", len(df))

if __name__ == "__main__":
    main()
