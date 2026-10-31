"""Freight cost prediction + vessel-and-charter recommendation (dry bulk by bulk carrier to the East Coast of India).
Every number comes from a trained model. Calculations use unrounded values; rounding happens only for display.
The recommendation layer only ranks model outputs; the RL policy (or the user) chooses the ranking profile."""
import re, time, math, secrets, datetime as dt
import numpy as np, pandas as pd
from fastapi import HTTPException
from Backend import config
from Backend.database import db, now, iso, j, unj
from Backend.ml.domain import *
from Backend.ml.features import RAW, FEATURES, COA_FEATURES, add_derived, GROUPS
from Backend.services import model_loader, rl_service, audit_service
from Backend.services.data_store import store
from Backend.services.explain_service import shapley

CHARTER_KEYS = ["Voyage charter", "Time charter", "COA"]
MODEL_OF = {"Voyage charter": "voyage", "Time charter": "tc_cost", "COA": "coa"}
REQUIRED = ["origin", "destination", "distance_nm", "cargo_type", "tonnage", "vessel_type", "transport_mode", "shipment_month", "bdi", "usd_inr"]
LIMITS = {"distance_nm": (50, 15000), "tonnage": (500, 400000), "bdi": (300, 6000), "usd_inr": (50, 120)}
AVG_DELAY_DAYS = 5.2     # mean extra days of a delayed voyage in the training data
MAX_LIFTINGS = 4
PROFILES = ["auto", "lowest_cost", "lowest_risk", "balanced"]
GUIDE = {
    "Voyage charter": {"fit": "One known shipment. The shipowner takes the fuel, port fees and delay-cost risk and quotes one price per tonne."},
    "Time charter": {"fit": "You control the ship and pay hire for every day plus fuel and port fees. It wins when the market is soft, the route is quick and delays are unlikely."},
    "COA": {"fit": "Several liftings over a year at one per-tonne rate. The owner keeps the fuel, port and operating cost, and gives a discount for a volume commitment."},
    "Bareboat charter": {"fit": "You lease the empty ship and crew and manage it yourself. It is not used for buying one cargo, so it is never recommended here."}}

def _num(p, k, lo, hi, label):
    try: v = float(p[k])
    except Exception: raise HTTPException(status_code=422, detail="%s must be a number." % label)
    if not (lo <= v <= hi): raise HTTPException(status_code=422, detail="%s must be between %s and %s." % (label, lo, hi))
    return v

def clean(p):
    out = {}
    for k in REQUIRED:
        if p.get(k) in (None, ""): raise HTTPException(status_code=422, detail="Missing field: %s" % k)
    for k, (lo, hi) in LIMITS.items(): out[k] = _num(p, k, lo, hi, k)
    if p["origin"] not in ORIGIN_BY_ID: raise HTTPException(status_code=422, detail="Unknown origin.")
    if p["destination"] not in PORT_BY_ID: raise HTTPException(status_code=422, detail="Unknown destination port. Only East Coast of India ports are supported.")
    if p["cargo_type"] not in CARGO_TYPES: raise HTTPException(status_code=422, detail="Unknown cargo type.")
    vt = p["vessel_type"]
    if vt != "Automatic" and vt not in VESSELS: raise HTTPException(status_code=422, detail="Unknown vessel type.")
    if p["transport_mode"] != MODES[0]:
        raise HTTPException(status_code=422, detail="'%s' is not supported. The models cover dry-bulk cargo moved by bulk carrier (Handysize, Supramax, Panamax, Capesize) only; there is no container or multimodal freight data, so no prediction is made." % p["transport_mode"])
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(p["shipment_month"])): raise HTTPException(status_code=422, detail="Shipment month must look like 2025-03.")
    ch = p.get("charter_type") or "Voyage charter"
    if ch == "Bareboat charter": raise HTTPException(status_code=422, detail="A bareboat charter leases the empty ship and needs your own crew and management, so it is not a cargo-procurement option. Choose voyage charter, time charter or COA.")
    if ch not in CHARTER_KEYS: raise HTTPException(status_code=422, detail="Unknown charter type.")
    prof = p.get("profile") or "auto"
    if prof not in PROFILES: raise HTTPException(status_code=422, detail="Unknown recommendation profile.")
    av = p.get("annual_volume_t"); av = float(av) if av not in (None, "") else out["tonnage"]
    if av < out["tonnage"] or av > 5_000_000: raise HTTPException(status_code=422, detail="Planned annual volume must be at least this shipment and at most 5,000,000 t.")
    out.update({k: p[k] for k in ("origin", "destination", "cargo_type", "transport_mode", "shipment_month")}); out.update(vessel_type=vt, charter_type=ch, annual_volume_t=av, profile=prof)
    if p.get("max_budget_usd_t") not in (None, ""): out["max_budget_usd_t"] = _num(p, "max_budget_usd_t", 1, 1000, "Maximum freight budget")
    if p.get("max_delay_risk_pct") not in (None, ""): out["max_delay_risk_pct"] = _num(p, "max_delay_risk_pct", 1, 100, "Maximum delay risk")
    if p.get("procurement_usd_t") not in (None, ""): out["procurement_usd_t"] = _num(p, "procurement_usd_t", 1, 5000, "Procurement price")
    if p.get("required_arrival") not in (None, ""):
        try: d = dt.date.fromisoformat(str(p["required_arrival"])); out["required_arrival"] = d.isoformat()
        except Exception: raise HTTPException(status_code=422, detail="Required arrival date must look like 2025-03-28.")
        if d < dt.date.fromisoformat(out["shipment_month"] + "-01"): raise HTTPException(status_code=422, detail="The required arrival date is before the start of the shipment month.")
    if p.get("cargo_grade"): out["cargo_grade"] = str(p["cargo_grade"])[:60]
    return out

def feature_row(inp, ctx, vessel, tonnage=None, ratio=None):
    f = dict(ctx["features"]); mo = int(inp["shipment_month"][5:7]); t = tonnage or inp["tonnage"]
    f.update(distance_nm=inp["distance_nm"], tonnage=t, month_sin=float(np.sin(2 * np.pi * mo / 12)), month_cos=float(np.cos(2 * np.pi * mo / 12)), origin=inp["origin"], port=inp["destination"],
             cargo_type=inp["cargo_type"], vessel_type=vessel, annual_volume_ratio=(ratio if ratio is not None else inp["annual_volume_t"] / t))
    return f

def _adj(card, key): return float(card.get("intervals", {}).get(key, {}).get("adjust", 0.0))

def _predict_frame(models, card, rows):
    X = add_derived(pd.DataFrame(rows)); out = {}
    for key in ("voyage", "tc_cost", "coa"):
        cols = COA_FEATURES if key == "coa" else FEATURES; a = _adj(card, key)
        out[key] = (models[key].predict(X[cols]), models[key + "_q10"].predict(X[cols]) - a, models[key + "_q90"].predict(X[cols]) + a)
    out["hire"] = models["tc_hire"].predict(X[FEATURES]); out["transit"] = models["transit"].predict(X[FEATURES]); out["fixture"] = models["fixture"].predict(X[FEATURES]); out["risk"] = models["risk"].predict_proba_pos(X[FEATURES])
    return out

def evaluate(inp, ctx, models, card):
    """All vessel x charter combinations. Where cargo exceeds what one vessel (or the port) can take, a multi-lifting alternative is calculated and compared."""
    port = PORT_BY_ID[inp["destination"]]; port_cap = VESSELS[port["max_vessel"]]["capacity"]; ratio_user = inp["annual_volume_t"] / inp["tonnage"]; rows, meta = [], []
    for v in VESSELS:
        cap = VESSELS[v]["capacity"]; usable = min(cap, port_cap if vessel_fits_port(v, inp["destination"]) else 0)
        if not vessel_fits_port(v, inp["destination"]): n, t = 1, inp["tonnage"]; kind = "port_limit"
        elif inp["tonnage"] <= cap: n, t = 1, inp["tonnage"]; kind = "single"
        else:
            n = math.ceil(inp["tonnage"] / cap); t = inp["tonnage"] / n; kind = "multi" if n <= MAX_LIFTINGS else "too_many"
        rows.append(feature_row(inp, ctx, v, t, inp["annual_volume_t"] / t)); meta.append((v, n, t, kind))
    P = _predict_frame(models, card, rows); out = []
    for i, (v, n, t, kind) in enumerate(meta):
        cap = VESSELS[v]["capacity"]
        for ch in CHARTER_KEYS:
            key = MODEL_OF[ch]; rate, lo, hi = float(P[key][0][i]), float(P[key][1][i]), float(P[key][2][i]); lo, hi = min(lo, rate), max(hi, rate)
            reason = None
            if kind == "port_limit": reason = "%s cannot call at %s (largest allowed: %s)." % (v, inp["destination"], port["max_vessel"])
            elif kind == "too_many": reason = "Cargo of %s t would need more than %d liftings on a %s." % (format(int(inp["tonnage"]), ","), MAX_LIFTINGS, v)
            elif ch == "COA" and ratio_user < MIN_COA_RATIO: reason = "A COA needs at least %d liftings a year (planned: %.1f)." % (MIN_COA_RATIO, ratio_user)
            p1 = float(P["risk"][i]); p_any = 1 - (1 - p1) ** n; buyer = p_any if ch == "Time charter" else p_any * 0.5
            hire = float(P["hire"][i]); exposure = (p1 * AVG_DELAY_DAYS * hire / t * n / n) if ch == "Time charter" else 0.0
            out.append({"vessel": v, "charter": ch, "liftings": n, "lifting_t": round(t), "multi": n > 1, "feasible": reason is None, "reason": reason, "capacity_t": cap, "utilisation_pct": round(t / cap * 100, 1),
                        "rate_exact": rate, "rate": round(rate, 2), "total_exact": rate * inp["tonnage"], "total": round(rate * inp["tonnage"]), "lower": round(lo, 2), "upper": round(hi, 2), "total_lower": round(lo * inp["tonnage"]), "total_upper": round(hi * inp["tonnage"]),
                        "transit_days": round(float(P["transit"][i]), 1), "delay_risk_pct": round(p_any * 100, 1), "buyer_risk_pct": round(buyer * 100, 1), "availability_days": round(float(P["fixture"][i]), 1),
                        "hire_usd_day": round(hire) if ch == "Time charter" else None, "delay_exposure_usd_t": round(exposure, 2), "basis": CHARTERS[ch]["basis"], "bunkers": CHARTERS[ch]["bunkers"], "port_fees": CHARTERS[ch]["port_fees"], "control": CHARTERS[ch]["control"]})
    return out

def _arrival(inp, o):
    start = dt.date.fromisoformat(inp["shipment_month"] + "-01"); return (start + dt.timedelta(days=o["availability_days"] + o["transit_days"])).isoformat()

def apply_constraints(options, inp):
    for o in options:
        o["est_arrival"] = _arrival(inp, o) if o["feasible"] else None; flags = []
        if o["feasible"]:
            if inp.get("max_budget_usd_t") and o["rate_exact"] > inp["max_budget_usd_t"]: flags.append("over budget")
            if inp.get("max_delay_risk_pct") and o["delay_risk_pct"] > inp["max_delay_risk_pct"]: flags.append("delay risk above your limit")
            if inp.get("required_arrival") and o["est_arrival"] > inp["required_arrival"]: flags.append("expected after your required arrival date")
        o["constraint_flags"] = flags; o["meets_constraints"] = o["feasible"] and not flags

def rank(options, arm, inp):
    """Profile-consistent ranking. lowest_cost: cost only. lowest_risk: lowest delay risk among options within the cost tolerance of the cheapest.
    balanced: explicit weighted sum of min-max normalised cost, transit time and delay risk."""
    apply_constraints(options, inp)
    feas = [o for o in options if o["feasible"]]
    if not feas: raise HTTPException(status_code=422, detail="No vessel and charter combination fits this shipment. Check the cargo size, port and planned annual volume.")
    pool = [o for o in feas if o["meets_constraints"]]; constraint_note = None
    if not pool and any(o["constraint_flags"] for o in feas): pool = feas; constraint_note = "No option meets all of your constraints (budget, arrival date, delay-risk limit); the best compromise is shown."
    def norm(key, group):
        vals = [o[key] for o in group]; lo, hi = min(vals), max(vals); return {id(o): (0.0 if hi == lo else (o[key] - lo) / (hi - lo)) for o in group}
    w = rl_service.ARMS[arm]["w"]; ranked_pool = pool
    if arm == "lowest_risk":
        cheapest = min(o["rate_exact"] for o in pool); ranked_pool = [o for o in pool if o["rate_exact"] <= cheapest * (1 + config.RISK_PROFILE_COST_TOLERANCE)] or pool
    nc, nt, nr = norm("rate_exact", ranked_pool), norm("transit_days", ranked_pool), norm("buyer_risk_pct", ranked_pool)
    for o in options: o["score"] = None
    for o in ranked_pool: o["score"] = round(w[0] * nc[id(o)] + w[1] * nt[id(o)] + w[2] * nr[id(o)] + 1e-6 * o["rate_exact"] / 100, 6)
    best = min(ranked_pool, key=lambda o: (o["score"], o["buyer_risk_pct"], o["rate_exact"]))
    for key, badge in (("rate_exact", "Lowest cost"), ("transit_days", "Fastest"), ("buyer_risk_pct", "Lowest risk"), ("availability_days", "Quickest to fix")):
        m = min(o[key] for o in feas)
        for o in feas:
            if o[key] == m: o.setdefault("badges", []).append(badge)
    for o in options:
        o.setdefault("badges", [])
        o["vs_best"] = {"rate": round(o["rate_exact"] - best["rate_exact"], 2), "transit_days": round(o["transit_days"] - best["transit_days"], 1), "risk_pts": round(o["buyer_risk_pct"] - best["buyer_risk_pct"], 1), "availability_days": round(o["availability_days"] - best["availability_days"], 1)}
    return best, feas, ranked_pool, constraint_note

def season_info(month):
    mo = int(month[5:7]); name = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][mo - 1]
    if mo in CYCLONE: t = "%s is in the Bay of Bengal cyclone season. East-coast ports can close for a day or more, so the models expect higher delay risk and longer waits to fix a vessel." % name; k = "cyclone"
    elif mo in MONSOON: t = "%s is in the south-west monsoon. Rough seas on the long approaches add some delay risk and slightly longer fixture times." % name; k = "monsoon"
    else: t = "%s is a fair-weather month for the east coast, normally the lowest delay risk of the year." % name; k = "fair"
    return {"month": name, "kind": k, "text": t}

def data_warnings(inp, ctx, card, dsmeta):
    W = []; ranges = card.get("training_ranges", {})
    if ctx["stale_months"] > 0: W.append("STALE DATA: the datasets end in %s, so the market indicators are the latest observations (%s), carried forward for a %s shipment. This is an estimate based on data up to %d month(s) older than the forecast cutoff, not live market data." % (ctx["latest_data_month"], ctx["observations"]["bdi"]["observed_month"], inp["shipment_month"], ctx["stale_months"]))
    sk = card.get("skill_vs_baseline_pct", {})
    if sk.get("fixture", 0) < 0: W.append("The vessel-availability estimate did not beat the simple historical average on the 2024 hold-out (skill %.1f%%): treat the 'days to fix a vessel' figure as indicative only." % sk["fixture"])
    if card.get("data_provenance") != "real": W.append("The models in this build were trained on SIMULATED data. Treat every number as a demonstration estimate, not a verified real-world forecast.")
    f = ctx["features"]; checks = {"bdi": f["bdi"], "usd_inr": f["usd_inr"], "wb_price": f["wb_price"], "distance_nm": inp["distance_nm"], "tonnage": inp["tonnage"], "port_util_pct": f["port_util_pct"], "port_wait_days": f["port_wait_days"]}
    for k, v in checks.items():
        r = ranges.get(k)
        if r and not (r[0] <= v <= r[1]): W.append("%s = %s is outside the range the models were trained on (%s to %s), so the prediction is less reliable." % (k, round(v, 2), r[0], r[1]))
    return W

def season_note_ok(): return True

def rationale(best, pool, feas, pick, arm, inp, season, prof_label):
    A = rl_service.ARMS[arm]; L = []
    others = sorted([o for o in pool if o is not best], key=lambda o: o["score"] if o["score"] is not None else 9)
    lab = lambda o: ("%d x %s (%s t each)" % (o["liftings"], o["vessel"], format(o["lifting_t"], ","))) if o["multi"] else o["vessel"]
    L.append("Profile: %s, which %s. The %s on %s ranks first of %d candidates." % (prof_label, A["text"], best["charter"].lower(), lab(best), len(pool)))
    L.append("Expected cost is $%.2f per tonne, $%s in total (%s t x $%.4f/t). The 80%% prediction interval is $%.2f to $%.2f per tonne." % (best["rate"], format(best["total"], ","), format(int(inp["tonnage"]), ","), best["rate_exact"], best["lower"], best["upper"]))
    L.append("Transit is about %.1f days with a %.1f%% modelled chance of delay%s; a suitable vessel can typically be fixed in about %.1f days." % (best["transit_days"], best["delay_risk_pct"], " (any of %d liftings)" % best["liftings"] if best["multi"] else "", best["availability_days"]))
    for o in others[:2]:
        d = o["vs_best"]; L.append("Trade-off vs %s on %s: %s$%.2f per tonne, %s%.1f days, %s%.1f points of delay risk." % (o["charter"].lower(), lab(o), "+" if d["rate"] >= 0 else "-", abs(d["rate"]), "+" if d["transit_days"] >= 0 else "-", abs(d["transit_days"]), "+" if d["risk_pts"] >= 0 else "-", abs(d["risk_pts"])))
    for o in [o for o in feas if o["vessel"] == best["vessel"] and o["charter"] != best["charter"] and not o["multi"]]:
        if o["charter"] == "Time charter": L.append("A time charter of the same ship would cost $%.2f per tonne, but you would pay hire (about $%s a day) for every delay day: modelled exposure $%.2f per tonne." % (o["rate"], format(o["hire_usd_day"] or 0, ","), o["delay_exposure_usd_t"]))
    L.append(season["text"])
    L.append("The cargo uses %.0f%% of the usable capacity of each %s." % (best["utilisation_pct"], best["vessel"]))
    cheapest = min(feas, key=lambda o: o["rate_exact"]); safest = min(feas, key=lambda o: o["buyer_risk_pct"])
    if best is not cheapest: L.append("The cheapest feasible option is the %s on %s at $%.2f per tonne; it was not chosen because of the %s profile." % (cheapest["charter"].lower(), lab(cheapest), cheapest["rate"], prof_label.lower()))
    if best is not safest and arm != "lowest_cost": L.append("The lowest-risk feasible option is the %s on %s (%.1f%% buyer risk)." % (safest["charter"].lower(), lab(safest), safest["buyer_risk_pct"]))
    if pick is not None and (pick["vessel"] != best["vessel"] or pick["charter"] != best["charter"]):
        d = pick["vs_best"]; L.append("Your selection (%s, %s) %s." % (pick["charter"].lower(), pick["vessel"], ("costs $%.2f per tonne %s than the recommendation and %s" % (abs(d["rate"]), "more" if d["rate"] > 0 else "less", "has the same transit time" if abs(d["transit_days"]) < 0.05 else ("takes %.1f days %s" % (abs(d["transit_days"]), "longer" if d["transit_days"] > 0 else "less")))) if pick["feasible"] else "is not feasible: " + (pick["reason"] or "")))
    elif pick is not None: L.append("This matches the combination you selected.")
    return L

def landed_block(inp, best, comparison):
    if not inp.get("procurement_usd_t"): return None
    proc = inp["procurement_usd_t"]; fr = best["rate_exact"]; landed = proc + fr
    return {"currency": "USD", "unit": "USD per tonne", "label": "Procurement + freight (partial landed cost)", "procurement_usd_t": proc, "freight_usd_t": round(fr, 4), "landed_usd_t": round(landed, 4), "procurement_total_usd": round(proc * inp["tonnage"]), "freight_total_usd": round(fr * inp["tonnage"]), "landed_total_usd": round(landed * inp["tonnage"]),
            "included": ["Cargo procurement price you entered", "Predicted freight for the recommended option (includes the shipowner's fuel and port costs under voyage and COA, or hire, fuel, port fees and expected delay days under time charter)"],
            "excluded": ["Cargo insurance", "Import duties and taxes", "Discharge-port handling charges outside the freight quote", "Demurrage or inventory cost of late cargo", "Incoterm-specific charges"],
            "note": "This is NOT a full landed cost: the excluded items need your own quotes. Nothing is double-counted.",
            "break_even": [{"origin": c["origin"], "freight_usd_t": c["freight_usd_t"], "max_fob_usd_t": round(landed - c["freight_usd_t"], 2)} for c in comparison if c["origin"] != inp["origin"]]}

def origin_comparison(inp, st, arm):
    out = []
    for o in ORIGINS:
        try:
            i2 = dict(inp); i2["origin"] = o["id"]; i2["distance_nm"] = distance_nm(o["id"], inp["destination"]); c2 = store().context(o["id"], inp["destination"], inp["cargo_type"], inp["shipment_month"])
            op = evaluate(i2, c2, st["models"], st["card"]); b, _, _, _ = rank(op, arm, i2)
            out.append({"origin": o["id"], "distance_nm": i2["distance_nm"], "vessel": b["vessel"], "charter": b["charter"], "freight_usd_t": round(b["rate_exact"], 4), "freight_total_usd": round(b["total_exact"]), "transit_days": b["transit_days"], "delay_risk_pct": b["delay_risk_pct"]})
        except HTTPException: continue
    return sorted(out, key=lambda x: x["freight_usd_t"])

def predict(user, payload):
    t0 = time.perf_counter(); st = model_loader.get(); models = st["models"]; card = st["card"]
    try:
        inp = clean(payload); ds = store()
        ctx0 = ds.context(inp["origin"], inp["destination"], inp["cargo_type"], inp["shipment_month"])
        overrides = []
        if abs(inp["bdi"] - ctx0["features"]["bdi"]) > 0.005 * ctx0["features"]["bdi"]: overrides.append({"field": "Baltic Dry Index", "dataset_value": round(ctx0["features"]["bdi"], 1), "used": inp["bdi"]})
        if abs(inp["usd_inr"] - ctx0["features"]["usd_inr"]) > 0.002 * ctx0["features"]["usd_inr"]: overrides.append({"field": "USD/INR", "dataset_value": round(ctx0["features"]["usd_inr"], 3), "used": inp["usd_inr"]})
        ctx = ds.context(inp["origin"], inp["destination"], inp["cargo_type"], inp["shipment_month"], bdi=inp["bdi"], usd_inr=inp["usd_inr"])
        options = evaluate(inp, ctx, models, card)
        x = rl_service.context_vector(inp, ctx)
        if inp["profile"] == "auto": arm, prop, explored, pver, det = rl_service.select_arm(x); source = "policy"
        else: arm, prop, explored, pver, source = inp["profile"], 1.0, False, rl_service.active()["version"], "user"
        best, feas, pool, cnote = rank(options, arm, inp); prof_label = rl_service.ARMS[arm]["label"]
        automatic = inp["vessel_type"] == "Automatic"
        pick = best if automatic else next((o for o in sorted(options, key=lambda o: (not o["feasible"], o["multi"])) if o["vessel"] == inp["vessel_type"] and o["charter"] == inp["charter_type"]), None)
        pick["selected"] = True; best["recommended"] = True
        key = MODEL_OF[pick["charter"]]; feats = COA_FEATURES if key == "coa" else FEATURES
        vrow = feature_row(inp, ctx, pick["vessel"], pick["lifting_t"] if pick["multi"] else None)
        ex = shapley(models[key], vrow, st["background"], feats, add_derived); ex["model"] = key
        ex["reconciles"] = bool(ex.pop("exact_ok")) and abs(ex["base_value"] + sum(c["impact"] for c in ex["contributions"]) - ex["prediction"]) < 0.005
        ex["method"] = "Exact Shapley values over %d factor groups against a background sample of %d training shipments (interventional; derived features such as sea days and utilisation are recomputed for every coalition). The impacts add up exactly to the model's prediction minus the background average." % (len(ex["contributions"]), len(st["background"]))
        season = season_info(inp["shipment_month"]); warnings = data_warnings(inp, ctx, card, ds.max_month)
        if cnote: warnings.append(cnote)
        if overrides: warnings.append("Manual override: " + "; ".join("%s %s (dataset value %s)" % (o["field"], o["used"], o["dataset_value"]) for o in overrides) + ". The forecast uses your values.")
        if not pick["feasible"]: warnings.append(pick["reason"])
        if pick["multi"]: warnings.append("This cargo needs %d separate liftings of about %s t on a %s; cost, risk and availability are calculated for that plan." % (pick["liftings"], format(pick["lifting_t"], ","), pick["vessel"]))
        if pick["utilisation_pct"] < 40: warnings.append("Low vessel utilisation (%.0f%%) raises the cost per tonne." % pick["utilisation_pct"])
        pb = ctx["display"]["port"]; share = inp["tonnage"] / (pb["typical_monthly_mt"] * 1e6) * 100
        cap_check = {"share_of_monthly_pct": round(share, 2), "status": "ok" if share < 6 else "caution" if share < 10 else "high",
                     "message": ("This call is %.1f%% of %s's typical monthly coal throughput (%.1f Mt): realistic for the route." % (share, inp["destination"], pb["typical_monthly_mt"])) if share < 6 else
                                ("This call is %.1f%% of %s's typical monthly coal throughput. Check berth availability." % (share, inp["destination"])) if share < 10 else
                                ("This call is %.1f%% of %s's typical monthly coal throughput, which is unusually large for one call." % (share, inp["destination"]))}
        key_best = lambda vv, sel: sel[0] if sel else None
        by_vessel = []
        for v in VESSELS:
            c = [o for o in options if o["vessel"] == v and o["feasible"]]; by_vessel.append(min(c, key=lambda o: (o["score"] is None, o["score"] or 9, o["rate_exact"])) if c else next(o for o in options if o["vessel"] == v))
        by_charter = [min([o for o in feas if o["charter"] == c], key=lambda o: (o["score"] is None, o["score"] or 9)) if any(o["charter"] == c for o in feas) else next(o for o in options if o["charter"] == c) for c in CHARTER_KEYS]
        orig_cmp = origin_comparison(inp, st, arm); landed = landed_block(inp, best, orig_cmp)
        latency = round((time.perf_counter() - t0) * 1000, 1); pid = "P-" + secrets.token_hex(4).upper()
        icard = card.get("intervals", {}).get(key, {}); infeas = [o for o in options if not o["feasible"] and o["charter"] == "Voyage charter"]; multi = [o for o in options if o["multi"] and o["charter"] == "Voyage charter" and o["feasible"]]
        mn = lambda k: min(feas, key=lambda o: o[k])
        trace = [{"step": "Shipment input validation", "detail": "%s to %s (%s nm), %s, %s t, month %s, bulk carrier. Route, cargo, vessel-class and month checks passed%s. Training ranges checked: %s." % (inp["origin"], inp["destination"], format(int(inp["distance_nm"]), ","), inp["cargo_type"].lower(), format(int(inp["tonnage"]), ","), inp["shipment_month"], "; %d manual override(s) flagged" % len(overrides) if overrides else "; market inputs taken from the datasets", "all inside" if not any("outside the range" in w for w in warnings) else "some outside (see warnings)")},
                 {"step": "Freight-rate forecasting for feasible vessel classes", "detail": "Voyage, time-charter and COA models scored %d vessel classes (%d combinations) using market data observed up to %s (forecast cutoff %s%s). 80%% intervals use conformalised quantile regression with %.0f%% coverage on the 2024 hold-out." % (len(VESSELS), len(options), ctx["observations"]["bdi"]["observed_month"], ctx["forecast_cutoff"], ", STALE by %d month(s)" % ctx["stale_months"] if ctx["stale_months"] else "", icard.get("coverage_test", 0) * 100)},
                 {"step": "Vessel and port compatibility checks", "detail": "%d of %d combinations are feasible. %s %s" % (len(feas), len(options), ("Not feasible: " + "; ".join("%s (%s)" % (o["vessel"], o["reason"]) for o in infeas) + ".") if infeas else "Every vessel class fits the cargo and the port.", ("Multi-lifting alternatives calculated for: " + ", ".join("%s x%d" % (o["vessel"], o["liftings"]) for o in multi) + ".") if multi else "")},
                 {"step": "Cost, transit-time, delay-risk and utilisation comparison", "detail": "%s profile (weights cost/time/risk = %.2f/%.2f/%.2f)%s. Cheapest: %s on %s $%.2f/t; fastest: %s on %s %.1f d; lowest risk: %s on %s %.1f%%." % (prof_label, *rl_service.ARMS[arm]["w"], " with the lowest-risk rule limited to options within %d%% of the cheapest cost" % round(config.RISK_PROFILE_COST_TOLERANCE * 100) if arm == "lowest_risk" else "", mn("rate_exact")["charter"], mn("rate_exact")["vessel"], mn("rate_exact")["rate"], mn("transit_days")["charter"], mn("transit_days")["vessel"], mn("transit_days")["transit_days"], mn("buyer_risk_pct")["charter"], mn("buyer_risk_pct")["vessel"], mn("buyer_risk_pct")["buyer_risk_pct"])},
                 {"step": "Final recommendation with reasons, alternatives, uncertainty and limitations", "detail": "%s on %s at $%.2f/t (80%% interval $%.2f to $%.2f), %.1f days, %.1f%% delay risk. Limitations: %s" % (best["charter"], best["vessel"], best["rate"], best["lower"], best["upper"], best["transit_days"], best["delay_risk_pct"], " ".join(w for w in warnings if w.startswith(("STALE", "The models in this build"))) or "none beyond normal model error.")}]
        rec = {"vessel": best["vessel"], "charter": best["charter"], "profile": arm, "profile_label": prof_label, "profile_source": source, "policy_version": pver, "exploration": explored, "propensity": round(prop, 4), "constraint_note": cnote,
               "weights": {"cost": rl_service.ARMS[arm]["w"][0], "time": rl_service.ARMS[arm]["w"][1], "risk": rl_service.ARMS[arm]["w"][2]}, "best": best, "options": options, "by_vessel": by_vessel, "by_charter": by_charter, "season": season,
               "rationale": rationale(best, pool, feas, pick, arm, inp, season, prof_label), "trace": trace, "origin_comparison": orig_cmp,
               "charter_guide": [{"charter": k, "basis": v["basis"], "bunkers": v["bunkers"], "port_fees": v["port_fees"], "control": v["control"], "fit": GUIDE[k]["fit"]} for k, v in CHARTERS.items()],
               "same_as_pick": best["vessel"] == pick["vessel"] and best["charter"] == pick["charter"]}
        result = {"id": pid, "created_at": iso(now()), "inputs": inp, "predicted_rate_usd_per_tonne": pick["rate"], "rate_exact": pick["rate_exact"], "predicted_total_usd": pick["total"], "lower_usd_per_tonne": pick["lower"], "upper_usd_per_tonne": pick["upper"], "total_lower_usd": pick["total_lower"], "total_upper_usd": pick["total_upper"],
                  "currency": "USD", "units": {"rate": "USD per metric tonne", "quantity": "metric tonnes", "total": "USD"}, "calculation": "%s t x $%.4f per tonne = $%s (unrounded rate, total rounded to the dollar)" % (format(int(inp["tonnage"]), ","), pick["rate_exact"], format(pick["total"], ",")),
                  "interval": {"level": 0.8, "method": icard.get("method"), "coverage_on_holdout": icard.get("coverage_test"), "meaning": "Range for the freight RATE, not a probability of delay."}, "delay": {"probability_pct": pick["delay_risk_pct"], "definition": "Modelled probability that the voyage runs 2 or more days beyond plan (separate from the rate interval)", "model_auc": card["risk_metrics"]["auc"], "brier": card["risk_metrics"]["brier"]},
                  "transit_days": pick["transit_days"], "delay_risk_pct": pick["delay_risk_pct"], "availability_days": pick["availability_days"], "hire_usd_day": pick["hire_usd_day"], "pick": pick,
                  "warnings": warnings, "overrides": overrides, "model": {"name": card["name"], "version": card["version"], "algorithm": card["selected_model"], "provenance": card.get("data_provenance")},
                  "context": {"month_requested": ctx["month_requested"], "month_used": ctx["month_used"], "fallback": ctx["fallback"], "stale_months": ctx["stale_months"], "forecast_cutoff": ctx["forecast_cutoff"], "latest_data_month": ctx["latest_data_month"], "observations": ctx["observations"],
                              "display": ctx["display"], "features": ctx["features"], "capacity_check": cap_check, "live_data": False},
                  "landed": landed, "explanation": ex, "recommendation": rec}
        prid = db.execute("INSERT INTO predictions (public_id,user_id,created_at,origin,destination,cargo_type,transport_mode,tonnage,rate,total,latency_ms,model_version,inputs_json,result_json) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                          (pid, user["id"], now(), inp["origin"], inp["destination"], inp["cargo_type"], inp["transport_mode"], inp["tonnage"], pick["rate_exact"], pick["total_exact"], latency, card["version"], j(inp), j(result)))
        db.execute("INSERT INTO recommendations (prediction_id,user_id,created_at,arm,policy_version,propensity,explored,recommended_vessel,recommended_charter,profile_source,context_json,options_json,trace_json) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   (prid, user["id"], now(), arm, pver, prop, 1 if explored else 0, best["vessel"], best["charter"], source, j({"x": x, "features": ctx["features"]}), j(options), j(trace)))
        audit_service.log("prediction", "info", user["email"], "Prediction %s completed" % pid); result["latency_ms"] = latency
        return result
    except HTTPException as e:
        audit_service.log("prediction_failed", "error", user["email"], "Prediction failed: %s" % e.detail); raise
    except Exception as e:
        import traceback; traceback.print_exc()
        audit_service.log("prediction_failed", "error", user["email"], "Prediction error: %s" % e); raise HTTPException(status_code=500, detail="The prediction could not be completed.")

def brief(r):
    res = unj(r["result_json"], {})
    return {"id": r["public_id"], "created_at": iso(r["created_at"]), "origin": r["origin"], "destination": r["destination"], "cargo_type": r["cargo_type"], "transport_mode": r["transport_mode"],
            "tonnage": r["tonnage"], "predicted_rate_usd_per_tonne": r["rate"], "predicted_total_usd": r["total"], "recommended_vessel": r.get("recommended_vessel"), "recommended_charter": r.get("recommended_charter"),
            "charter_type": (res.get("inputs") or {}).get("charter_type"), "feedback": r.get("fb_status"), "reward": r.get("reward"), "detail": res}

def list_predictions(user, limit=500):
    rows = db.query("SELECT p.*, r.recommended_vessel, r.recommended_charter, f.used AS fb_used, rr.reward AS reward FROM predictions p LEFT JOIN recommendations r ON r.prediction_id=p.id LEFT JOIN feedback f ON f.recommendation_id=r.id LEFT JOIN reward_records rr ON rr.feedback_id=f.id WHERE p.user_id=%s ORDER BY p.created_at DESC, p.id DESC LIMIT %s", (user["id"], limit))
    for r in rows: r["fb_status"] = None if r["fb_used"] is None else ("used" if r["fb_used"] else "not_used")
    return [brief(r) for r in rows]

def get_prediction(user, public_id):
    r = db.one("SELECT * FROM predictions WHERE public_id=%s AND user_id=%s", (public_id, user["id"]))
    if not r: raise HTTPException(status_code=404, detail="Prediction not found.")
    return unj(r["result_json"], {})

def summary(user):
    p = list_predictions(user, 200); n = db.one("SELECT COUNT(*) AS c FROM predictions WHERE user_id=%s", (user["id"],))["c"]
    avg = db.one("SELECT AVG(rate) AS a FROM predictions WHERE user_id=%s", (user["id"],))["a"]
    last = list(reversed(p[:12])); pending = db.one("SELECT COUNT(*) AS c FROM recommendations r LEFT JOIN feedback f ON f.recommendation_id=r.id WHERE r.user_id=%s AND f.id IS NULL", (user["id"],))["c"]
    return {"predictions_made": n, "avg_predicted_rate": float(avg) if avg is not None else None, "shipments_analyzed": int(len(store().ship)), "last_activity": p[0]["created_at"] if p else None,
            "trend": {"labels": [x["created_at"][5:10] for x in last], "values": [x["predicted_rate_usd_per_tonne"] for x in last]}, "recent": p[:5], "feedback_pending": pending}

def model_info():
    card = model_loader.get()["card"]; ms = card.get("models", {})
    names = {"voyage": "Voyage charter rate", "tc_cost": "Time charter all-in cost", "tc_hire": "Time charter hire", "coa": "COA rate", "transit": "Transit time", "fixture": "Vessel availability (fixture days)", "risk": "Delay risk"}
    return {"name": card["name"], "version": card["version"], "algorithm": card["selected_model"], "target": card["target"], "trained_on": card["training_file"], "rows": card["rows"]["total"], "scope": card.get("scope"),
            "provenance": card.get("data_provenance"), "split": card["split"], "period": card["period"], "metrics": card["test_metrics"], "interval": card["interval"], "baselines": card.get("baselines", {}).get("voyage"), "skill_vs_baseline_pct": card.get("skill_vs_baseline_pct"),
            "recommendation_quality": card.get("recommendation_quality"), "feature_lags_months": card.get("feature_lags_months"), "transit_metrics": card["transit_metrics"]["test"], "risk_metrics": card["risk_metrics"], "trained_at": card["trained_at"],
            "feature_importance": [{"feature": i["label"], "dataset": i["dataset"], "value": i["importance"]} for i in card["feature_importance"]],
            "candidates": [{"name": k, "rmse": v["val"]["rmse"], "mae": v["val"]["mae"], "r2": v["val"]["r2"]} for k, v in card["candidates"].items()],
            "all_models": [{"key": k, "name": names.get(k, k), "selected": v["selected"], "target": v["target"], "test": v["test"]} for k, v in ms.items()]}
