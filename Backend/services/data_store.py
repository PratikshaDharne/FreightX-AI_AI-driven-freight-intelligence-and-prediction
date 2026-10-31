"""Loads the six datasets once and answers context / analytics queries from them."""
import os, threading
import numpy as np, pandas as pd
from fastapi import HTTPException
from Backend.ml.domain import *
from Backend.ml.generate_datasets import PATHS
from Backend.ml.features import load_tables, WB_COL, CARGO_GROUP, LAGS

_lock = threading.Lock()
_ds = None

class DataStore:
    def __init__(self):
        self.tabs = load_tables(PATHS)
        self.master = pd.read_csv(PATHS["d6"])
        self.ship = pd.read_csv(PATHS["ship"])
        self.months = sorted(self.tabs["d3"]["month"].unique())
        self.min_month, self.max_month = self.months[0], self.months[-1]
        self.d3 = self.tabs["d3"].set_index("month"); self.d4 = self.tabs["d4"].set_index("month"); self.d2 = self.tabs["d2"].set_index("month")
        self.d5 = self.tabs["d5"]; self.d1 = self.tabs["d1"]
        self.ship["route"] = self.ship.origin + " \u2192 " + self.ship.port

    def clamp_month(self, m):
        if not m or len(m) != 7: raise HTTPException(status_code=422, detail="Shipment month must look like 2025-03.")
        return m

    def _obs(self, target, lag, last):
        """Month whose data is usable at the forecast cutoff (start of the target month) for a source with a publication lag."""
        want = pd.Period(target, "M") - lag; have = pd.Period(last, "M"); used = min(want, have)
        return str(used), int((want - used).n), str(want)

    def port_baseline(self, port, month):
        d = self.d5[self.d5.port == port].sort_values("month"); d = d[d.month <= month]
        last12 = d.tail(12); cur = d.iloc[-1]
        return {"typical_monthly_mt": round(float(last12.port_traffic_mt.mean()), 2), "peak_monthly_mt": round(float(last12.port_traffic_mt.max()), 2),
                "monthly_mt": round(float(cur.port_traffic_mt), 2), "utilisation_pct": round(float(cur.port_util_pct), 1), "waiting_days": round(float(cur.port_wait_days), 1),
                "capacity_mt": round(float(cur.capacity_mt), 2), "coast": cur.coast}

    def context(self, origin, port, cargo, month, bdi=None, usd_inr=None):
        """Market context at the FORECAST CUTOFF (start of `month`). Each source uses its publication lag; if the data ends earlier,
        the latest observation is carried forward and reported as stale. Nothing here is live market data."""
        month = self.clamp_month(month); last = self.max_month
        o3, s3, e3 = self._obs(month, LAGS["d3"], last); o4, s4, e4 = self._obs(month, LAGS["d4"], last); o2, s2, e2 = self._obs(month, LAGS["d2"], last)
        o5, s5, e5 = self._obs(month, LAGS["d5"], last); o1, s1, e1 = self._obs(month, LAGS["d1"], last)
        if o3 < self.min_month: raise HTTPException(status_code=422, detail="The datasets start in %s; choose a later shipment month." % self.min_month)
        r3, r4, r2 = self.d3.loc[o3], self.d4.loc[o4], self.d2.loc[o2]; col = WB_COL[cargo]
        pb = self.port_baseline(port, o5); p5 = self.d5[(self.d5.month == o5) & (self.d5.port == port)].iloc[0]
        c1 = self.d1[(self.d1.month == o1) & (self.d1.origin == origin) & (self.d1.cargo_group == CARGO_GROUP[cargo])].iloc[0]
        feats = {"bdi": float(bdi if bdi is not None else r3.bdi), "bdi_vol": float(r3.bdi_vol), "bdi_mom": float(r3.bdi_mom), "bdi_trend3": float(r3.bdi_trend3),
                 "usd_inr": float(usd_inr if usd_inr is not None else r4.usd_inr), "usd_inr_mom": float(r4.usd_inr_mom),
                 "wb_price": float(r2[col]), "wb_price_mom": float(r2[col + "_mom"]), "wb_trend3": float(r2[col + "_trend3"]), "wb_energy_index": float(r2.energy_index), "energy_trend3": float(r2.energy_trend3), "is_cyclone": float(int(month[5:7]) in CYCLONE), "is_monsoon": float(int(month[5:7]) in MONSOON),
                 "port_traffic_mt": float(p5.port_traffic_mt), "port_util_pct": float(p5.port_util_pct), "port_wait_days": float(p5.port_wait_days),
                 "comtrade_flow_kt": float(c1.comtrade_flow_kt), "comtrade_unit_value": float(c1.comtrade_unit_value)}
        names = {"Thermal coal": "World Bank thermal coal benchmark (Australia)", "Coking coal": "World Bank coking coal benchmark", "Other dry bulk": "World Bank iron ore benchmark"}
        def ob(src, om, stale, exp, lag, value): return {"source": src, "observed_month": om, "expected_month": exp, "lag_months": lag, "stale_months": stale, "kind": "observed" if stale == 0 else "carried forward (stale)", "value": value}
        observations = {"bdi": ob("DATASET3_baltic_dry_index", o3, s3, e3, LAGS["d3"], round(float(r3.bdi), 1)), "usd_inr": ob("DATASET4_usd_inr_monthly_2018_2024", o4, s4, e4, LAGS["d4"], round(float(r4.usd_inr), 3)),
                        "benchmark": ob("DATASET2_worldbank prices", o2, s2, e2, LAGS["d2"], round(float(r2[col]), 2)), "port": ob("DATASET5_india_major_ports_coal_traffic_2018_2024", o5, s5, e5, LAGS["d5"], round(float(p5.port_traffic_mt), 2)),
                        "trade": ob("Dataset UN Comtrade", o1, s1, e1, LAGS["d1"], round(float(c1.comtrade_flow_kt), 1))}
        stale = max(v["stale_months"] for v in observations.values())
        return {"month_requested": month, "month_used": o3, "fallback": stale > 0, "stale_months": stale, "features": feats, "dataset_range": [self.min_month, self.max_month], "forecast_cutoff": month + "-01",
                "latest_data_month": last, "observations": observations,
                "display": {
                    "bdi": {"value": round(float(r3.bdi), 1), "volatility_pct": round(float(r3.bdi_vol), 2), "mom_pct": round(float(r3.bdi_mom), 2), "source": "DATASET3_baltic_dry_index", "observed_month": o3},
                    "usd_inr": {"value": round(float(r4.usd_inr), 3), "mom_pct": round(float(r4.usd_inr_mom), 3), "source": "DATASET4_usd_inr_monthly_2018_2024", "observed_month": o4},
                    "benchmark": {"label": names[cargo], "value": round(float(r2[col]), 2), "unit": "USD/t", "mom_pct": round(float(r2[col + "_mom"]), 2), "energy_index": round(float(r2.energy_index), 1), "source": "DATASET2_worldbank prices", "observed_month": o2},
                    "port": dict(pb, port=port, source="DATASET5_india_major_ports_coal_traffic_2018_2024", observed_month=o5),
                    "trade": {"flow_kt": round(float(c1.comtrade_flow_kt), 1), "unit_value_usd_t": round(float(c1.comtrade_unit_value), 2), "origin": origin, "source": "Dataset UN Comtrade", "observed_month": o1}}}

    def options(self):
        return {"origins": ORIGINS, "ports": [{"id": p["id"], "coast": p["coast"], "max_vessel": p["max_vessel"]} for p in PORTS], "cargo_types": CARGO_TYPES,
                "vessel_types": [{"id": k, "capacity": v["capacity"]} for k, v in VESSELS.items()], "modes": [{"id": m, "supported": m == MODES[0], "note": None if m == MODES[0] else "Not supported: the models cover dry-bulk shipments by bulk carrier only."} for m in MODES], "charter_types": [{"id": k, **v} for k, v in CHARTERS.items()], "data_range": [self.min_month, self.max_month]}

    def analytics(self, f):
        df = self.ship
        opt = {"routes": sorted(df.route.unique().tolist()), "cargo": sorted(df.cargo_type.unique().tolist()), "modes": sorted(df.transport_mode.unique().tolist())}
        if f.get("from"): df = df[df.month >= f["from"]]
        if f.get("to"): df = df[df.month <= f["to"]]
        if f.get("route"): df = df[df.route == f["route"]]
        if f.get("cargo"): df = df[df.cargo_type == f["cargo"]]
        if f.get("mode"): df = df[df.transport_mode == f["mode"]]
        n = len(df)
        if n == 0:
            return {"options": opt, "kpis": {"shipments": 0, "avg_rate": 0, "total_tonnage": 0, "max_rate": 0, "top_route": "\u2014"}}
        r = df.freight_rate_usd_t; lo, hi = float(r.quantile(0.01)), float(r.quantile(0.99)); bins = np.linspace(lo, hi, 9)
        counts, _ = np.histogram(r.clip(lo, hi), bins=bins)
        def grp(key):
            g = df.groupby(key).agg(avg_rate=("freight_rate_usd_t", "mean"), count=("freight_rate_usd_t", "size"), tonnage=("tonnage", "sum")).reset_index()
            return [{"label": str(a[key]), "avg_rate": round(float(a.avg_rate), 2), "count": int(a["count"]), "tonnage": float(a.tonnage)} for _, a in g.iterrows()]
        routes = sorted(grp("route"), key=lambda x: -x["avg_rate"]); routes = [x for x in routes if x["count"] >= 5] or routes
        m = df.groupby("month").agg(c=("tonnage", "size"), t=("tonnage", "sum"), a=("freight_rate_usd_t", "mean")).reset_index()
        if len(m) > 24:
            m["q"] = m.month.str[:4] + " Q" + ((m.month.str[5:7].astype(int) - 1) // 3 + 1).astype(str); q = m.groupby("q").agg(c=("c", "sum"), t=("t", "sum")).reset_index()
            vol = {"labels": q.q.tolist(), "count": q.c.tolist(), "tonnage": q.t.tolist()}
        else: vol = {"labels": m.month.tolist(), "count": m.c.tolist(), "tonnage": m.t.tolist()}
        return {"options": opt, "kpis": {"shipments": int(n), "avg_rate": round(float(r.mean()), 2), "total_tonnage": float(df.tonnage.sum()), "max_rate": round(float(r.max()), 2), "top_route": routes[0]["label"] if routes else "\u2014"},
                "distribution": {"labels": ["$%d" % round(b) for b in bins[:-1]], "counts": counts.tolist()},
                "by_mode": sorted(grp("transport_mode"), key=lambda x: -x["avg_rate"]), "by_cargo": grp("cargo_type"), "top_routes": routes[:6], "volume": vol,
                "rate_trend": {"labels": m.month.tolist(), "values": m.a.round(2).tolist()}}

    def datasets_info(self):
        def span(d, c="month"): return [str(d[c].min()), str(d[c].max())]
        rows = [
            ("Dataset 1", "Dataset UN Comtrade", PATHS["d1"], self.d1, span(self.d1), "Bilateral coal trade flows into India by partner and cargo group", "comtrade_flow_kt, comtrade_unit_value"),
            ("Dataset 2", "DATASET2_worldbank prices", PATHS["d2"], self.tabs["d2"], span(self.tabs["d2"]), "World Bank commodity price benchmarks (coal, coking coal, iron ore, energy index)", "wb_price, wb_price_mom"),
            ("Dataset 3", "DATASET3_baltic_dry_index", PATHS["d3"], self.tabs["d3"], span(self.tabs["d3"]), "Baltic Dry Index: monthly level, volatility and momentum (built from the daily file)", "bdi, bdi_vol, bdi_mom"),
            ("Dataset 4", "DATASET4_usd_inr_monthly_2018_2024", PATHS["d4"], self.tabs["d4"], span(self.tabs["d4"]), "USD/INR monthly average exchange rate", "usd_inr, usd_inr_mom"),
            ("Dataset 5", "DATASET5_india_major_ports_coal_traffic_2018_2024", PATHS["d5"], self.d5, span(self.d5), "Coal traffic, utilisation and waiting days at 9 Indian major ports", "port_traffic_mt, port_util_pct, port_wait_days"),
            ("Dataset 6", "DATASET6_final_freight_forecasting2018_2024", PATHS["d6"], self.master, span(self.master), "Integrated monthly forecasting base (all sources joined)", "validation and trend targets"),
            ("Training table", "DATASET6_final_freight_forecasting2018_2024", PATHS["ship"], self.ship, span(self.ship), "Shipment-level table the models are trained on", "all model features and targets")]
        return [{"id": a, "folder": b, "file": os.path.basename(c), "rows": int(len(d)), "columns": len(d.columns), "from": s[0], "to": s[1], "description": desc, "feeds": feeds,
                 "size_kb": round(os.path.getsize(c) / 1024)} for a, b, c, d, s, desc, feeds in rows]


def store() -> DataStore:
    global _ds
    with _lock:
        if _ds is None: _ds = DataStore()
        return _ds
