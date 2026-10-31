"""Data Science lab: serves the training report and runs live what-if / month-planning queries on the trained models."""
import os, json, functools
import numpy as np
from fastapi import HTTPException
from Backend import config
from Backend.ml.domain import *
from Backend.services import model_loader, prediction_service as ps, rl_service
from Backend.services.data_store import store

@functools.lru_cache(maxsize=1)
def _report():
    p = os.path.join(config.ARTIFACT_DIR, "ds_report.json")
    if not os.path.exists(p): raise HTTPException(status_code=503, detail="The data science report is missing. Run: python -m Backend.ml.train_model")
    return json.load(open(p))

def report(): return _report()

def _inputs(q):
    inp = ps.clean({"origin": q["origin"], "destination": q["destination"], "distance_nm": q.get("distance_nm") or distance_nm(q["origin"], q["destination"]), "cargo_type": q["cargo_type"], "tonnage": q["tonnage"],
                    "vessel_type": q["vessel_type"], "transport_mode": q.get("transport_mode") or MODES[0], "shipment_month": q["month"], "bdi": q.get("bdi") or 1500, "usd_inr": q.get("usd_inr") or 83,
                    "charter_type": q.get("charter_type") or "Voyage charter", "annual_volume_t": q.get("annual_volume_t")})
    return inp

def _ctx(inp, month=None, bdi=None, fx=None):
    return store().context(inp["origin"], inp["destination"], inp["cargo_type"], month or inp["shipment_month"], bdi=bdi, usd_inr=fx)

def what_if(q):
    """Vary one input across a range and return what each trained model predicts for the chosen vessel."""
    st = model_loader.get(); inp0 = _inputs(q); var = q["variable"]; base_ctx = store().context(inp0["origin"], inp0["destination"], inp0["cargo_type"], inp0["shipment_month"])
    port = PORT_BY_ID[inp0["destination"]]; cap = min(VESSELS[inp0["vessel_type"]]["capacity"], VESSELS[port["max_vessel"]]["capacity"])
    if var == "bdi": vals = [int(v) for v in np.linspace(500, 4500, 12)]; labels = [str(v) for v in vals]
    elif var == "usd_inr": vals = [round(float(v), 1) for v in np.linspace(70, 95, 12)]; labels = [str(v) for v in vals]
    elif var == "tonnage": vals = [int(round(v / 500) * 500) for v in np.linspace(0.35 * cap, cap, 12)]; labels = ["%dk" % (v // 1000) for v in vals]
    elif var == "month": vals = ["2024-%02d" % m for m in range(1, 13)]; labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    else: raise HTTPException(status_code=422, detail="Variable must be bdi, usd_inr, tonnage or month.")
    rows = {"Voyage charter": [], "Time charter": [], "COA": []}; risk, avail, transit, best = [], [], [], []
    for v in vals:
        inp = dict(inp0)
        if var == "bdi": inp["bdi"] = v
        if var == "usd_inr": inp["usd_inr"] = v
        if var == "tonnage": inp["tonnage"] = float(v); inp["annual_volume_t"] = max(inp0["annual_volume_t"], 4 * float(v))
        if var == "month": inp["shipment_month"] = v; ctx = store().context(inp["origin"], inp["destination"], inp["cargo_type"], v)   # market data of that 2024 month
        else: ctx = store().context(inp["origin"], inp["destination"], inp["cargo_type"], inp["shipment_month"], bdi=inp["bdi"], usd_inr=inp["usd_inr"])
        opts = ps.evaluate(inp, ctx, st["models"], st["card"]); mine = [o for o in opts if o["vessel"] == inp0["vessel_type"]]
        for o in mine: rows[o["charter"]].append(o["rate"])
        risk.append(mine[0]["delay_risk_pct"]); avail.append(mine[0]["availability_days"]); transit.append(mine[0]["transit_days"])
        try: b = ps.rank(opts, "balanced", inp)[0]; best.append("%s \u00b7 %s" % (b["vessel"], b["charter"]))
        except HTTPException: best.append("none feasible")
    return {"variable": var, "labels": labels, "values": vals, "vessel": inp0["vessel_type"], "series": rows, "delay_risk_pct": risk, "availability_days": avail, "transit_days": transit, "best_combination": best,
            "note": "Month view uses the real 2024 market data of each month; other views change one input and keep the rest as selected."}

def planner(q):
    """Seasonal charter planner: for each calendar month, the best vessel and charter type under the balanced profile (2024 market data)."""
    st = model_loader.get(); inp0 = _inputs(q); out = []
    for m in range(1, 13):
        inp = dict(inp0); inp["shipment_month"] = "2024-%02d" % m; ctx = store().context(inp["origin"], inp["destination"], inp["cargo_type"], inp["shipment_month"])
        inp["bdi"], inp["usd_inr"] = ctx["features"]["bdi"], ctx["features"]["usd_inr"]
        opts = ps.evaluate(inp, ctx, st["models"], st["card"]); b, F, _, _ = ps.rank(opts, "balanced", inp); cheap = min(F, key=lambda o: o["rate_exact"])
        out.append({"month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][m - 1], "vessel": b["vessel"], "charter": b["charter"], "rate": b["rate"], "transit_days": b["transit_days"],
                    "delay_risk_pct": b["delay_risk_pct"], "availability_days": b["availability_days"], "cheapest_rate": cheap["rate"], "cheapest": "%s \u00b7 %s" % (cheap["vessel"], cheap["charter"]), "season": ps.season_info(inp["shipment_month"])["kind"],
                    "matrix": {"%s|%s" % (o["vessel"], o["charter"]): (o["rate"] if o["feasible"] else None) for o in opts}})
    cheapest = min(out, key=lambda r: r["rate"])
    return {"months": out, "cheapest_month": cheapest["month"], "note": "Based on the real market data of each month of 2024 (BDI, USD/INR, benchmark prices, port traffic) with your cargo, route and size."}
