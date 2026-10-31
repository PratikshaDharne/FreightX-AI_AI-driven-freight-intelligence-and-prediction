"""Controlled retrieval for Xkai. Knowledge = documented rules + dataset summaries + trained-model card +
the signed-in user's own predictions, recommendations and feedback + RL policy status. Nothing else."""
import os, re, functools
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from Backend import config
from Backend.database import db, unj, iso
from Backend.services import model_loader, rl_service, groq_service
from Backend.services.data_store import store

def _f(v, d=2): return format(v, ",.%df" % d)

@functools.lru_cache(maxsize=1)
def static_chunks():
    ch = []
    with open(os.path.join(config.KNOWLEDGE_DIR, "rules.md"), encoding="utf-8") as fh: md = fh.read()
    for sec in re.split(r"\n## ", md)[1:]:
        title, _, body = sec.partition("\n"); ch.append({"type": "rule", "title": "Documented rules: " + title.strip(), "text": body.strip()})
    ds = store(); d3, d4, d2 = ds.tabs["d3"].copy(), ds.tabs["d4"].copy(), ds.tabs["d2"].copy()
    for d in (d3, d4, d2): d["year"] = d.month.str[:4]
    y3 = d3.groupby("year").bdi.mean().round(0); hi = d3.loc[d3.bdi.idxmax()]; lo = d3.loc[d3.bdi.idxmin()]
    ch.append({"type": "dataset", "title": "Dataset 3: Baltic Dry Index", "text": "Monthly Baltic Dry Index, %s to %s. Yearly average level: %s. Highest month %s at %s points, lowest month %s at %s points. Average monthly volatility %.1f%%." % (
        ds.min_month, ds.max_month, ", ".join("%s %s" % (k, _f(v, 0)) for k, v in y3.items()), hi.month, _f(hi.bdi, 0), lo.month, _f(lo.bdi, 0), d3.bdi_vol.mean())})
    y4 = d4.groupby("year").usd_inr.mean().round(2)
    ch.append({"type": "dataset", "title": "Dataset 4: USD/INR exchange rate", "text": "Monthly average USD/INR, %s to %s. Yearly average: %s. Range %.2f to %.2f." % (ds.min_month, ds.max_month, ", ".join("%s %.2f" % (k, v) for k, v in y4.items()), d4.usd_inr.min(), d4.usd_inr.max())})
    g = d2.groupby("year")[["coal_australia_usd_t", "coking_coal_usd_t", "iron_ore_usd_t"]].mean().round(1)
    pk = d2.loc[d2.coal_australia_usd_t.idxmax()]
    ch.append({"type": "dataset", "title": "Dataset 2: World Bank commodity prices", "text": "Benchmark prices in USD per tonne. Yearly averages (thermal coal / coking coal / iron ore): %s. Thermal coal peaked in %s at $%.0f per tonne." % ("; ".join("%s %.0f / %.0f / %.0f" % (k, r.coal_australia_usd_t, r.coking_coal_usd_t, r.iron_ore_usd_t) for k, r in g.iterrows()), pk.name, pk.coal_australia_usd_t)})
    p = ds.d5[ds.d5.month >= "2024-01"].groupby("port").agg(t=("port_traffic_mt", "mean"), u=("port_util_pct", "mean"), w=("port_wait_days", "mean"), c=("capacity_mt", "mean"))
    ch.append({"type": "dataset", "title": "Dataset 5: India major ports coal traffic (2024 averages)", "text": "; ".join("%s: %.1f Mt per month, %.0f%% utilisation, %.1f waiting days, capacity %.1f Mt" % (k, r.t, r.u, r.w, r.c) for k, r in p.iterrows())})
    c = ds.d1[ds.d1.month >= "2024-01"].groupby("origin").agg(q=("comtrade_flow_kt", "sum"), v=("comtrade_unit_value", "mean"))
    ch.append({"type": "dataset", "title": "Dataset 1: UN Comtrade coal flows into India (2024)", "text": "; ".join("%s: %s kt imported in 2024, average unit value $%.0f per tonne" % (k, _f(r.q, 0), r.v) for k, r in c.iterrows())})
    s = ds.ship
    ch.append({"type": "dataset", "title": "Shipment training table summary", "text": "%s shipments. Average freight rate $%.2f per tonne, average transit %.1f days, %.0f%% delayed. By vessel (rate): %s. By origin (rate): %s. By transport mode (rate): %s." % (
        _f(len(s), 0), s.freight_rate_usd_t.mean(), s.transit_days.mean(), s.delayed.mean() * 100, ", ".join("%s $%.1f" % (k, v) for k, v in s.groupby("vessel_type").freight_rate_usd_t.mean().items()),
        ", ".join("%s $%.1f" % (k, v) for k, v in s.groupby("origin").freight_rate_usd_t.mean().items()), ", ".join("%s $%.1f" % (k, v) for k, v in s.groupby("transport_mode").freight_rate_usd_t.mean().items()))})
    m = ds.master.copy(); m["year"] = m.month.str[:4]
    ch.append({"type": "dataset", "title": "Dataset 6: integrated monthly forecasting base", "text": "Average monthly freight rate by year: %s." % ", ".join("%s $%.1f" % (k, v) for k, v in m.groupby("year").avg_freight_rate_usd_t.mean().items())})
    return ch

def model_chunks():
    st = model_loader.load()
    if not st["card"]: return [{"type": "model", "title": "Trained model", "text": "The trained model artifact is not loaded, so no model details are available."}]
    c = st["card"]; t = c["test_metrics"]; r = c["risk_metrics"]; ms = c.get("models", {})
    names = {"voyage": "voyage charter rate", "tc_cost": "time charter all-in cost", "tc_hire": "time charter daily hire", "coa": "COA rate", "transit": "transit time", "fixture": "vessel availability (days to fix a vessel)", "risk": "delay risk"}
    per = "; ".join("%s: %s, test MAE %s, R2 %s" % (names[k], v["selected"], v["test"].get("mae", "n/a"), v["test"].get("r2", "n/a")) for k, v in ms.items() if k in names and k != "risk")
    return [{"type": "model", "title": "Trained models and accuracy", "text": "%s version %s. Test year 2024 (never used for training): voyage charter rate MAE $%.2f, RMSE $%.2f, R2 %.3f, MAPE %.1f%%. The 80%% interval covered %.0f%% of test shipments. Delay-risk model AUC %.2f, Brier %.3f. Models: %s. Data provenance: %s. %s. Trained %s." % (
        c["name"], c["version"], t["mae"], t["rmse"], t["r2"], t["mape_pct"], c["interval"]["coverage_test"] * 100, r["auc"], r["brier"], per, c.get("data_provenance"), c["split"], c["trained_at"])},
            {"type": "model", "title": "Model comparison and feature importance", "text": "Validation RMSE by candidate for the voyage rate: %s. Permutation importance by factor group: %s." % (
                "; ".join("%s %.2f" % (k, v["val"]["rmse"]) for k, v in c["candidates"].items()), "; ".join("%s %.0f%%" % (i["label"], i["importance"] * 100) for i in c["feature_importance"]))}]

def prediction_chunk(res, fb=None):
    i = res["inputs"]; rec = res["recommendation"]; ex = res["explanation"]; best = rec["best"]
    top5 = sorted([o for o in rec["options"] if o["feasible"] and o.get("score") is not None], key=lambda o: o["score"])[:6]
    opts = "; ".join("%s on %s%s: $%.2f per tonne ($%s total), %.1f days, %.1f%% delay risk, %.1f days to fix a vessel, %.0f%% utilisation, score %.2f" % (o["charter"], o["vessel"], (" (%d liftings)" % o["liftings"]) if o.get("multi") else "", o["rate"], _f(o["total"], 0), o["transit_days"], o["delay_risk_pct"], o["availability_days"], o["utilisation_pct"], o["score"]) for o in top5)
    infeas = "; ".join("%s %s (%s)" % (o["charter"], o["vessel"], o["reason"]) for o in rec["options"] if not o["feasible"] and o["charter"] == "Voyage charter")
    why = " ".join(rec["rationale"][:6])
    tops = "; ".join("%s %s$%.2f" % (c["label"], "+" if c["impact"] >= 0 else "-", abs(c["impact"])) for c in ex["contributions"][:9])
    cx = res["context"]["display"]
    t = ("Prediction %s made %s. Route %s to %s, %s, %s t, month %s. User selected %s on a %s: cost $%.2f per tonne (80%% range $%.2f to $%.2f), total $%s, transit %.1f days, delay risk %.1f%%, about %.1f days to fix a vessel. "
         "RECOMMENDATION: a %s on a %s is recommended under the %s profile (policy version %d%s). Why: %s Best feasible combinations: %s. Not feasible for voyage charter: %s. Season: %s "
         "FACTOR IMPACTS in $/t against an average shipment of $%.2f for the selected charter model: %s. "
         "MARKET CONTEXT (%s): BDI %.0f, USD/INR %.2f, benchmark %s $%.0f/t, %s traffic %.1f Mt at %.0f%% utilisation with %.1f waiting days, %s trade flow %.0f kt.") % (
        res["id"], res["created_at"][:10], i["origin"], i["destination"], i["cargo_type"], _f(i["tonnage"], 0), i["shipment_month"], i["charter_type"].lower(), i["vessel_type"], res["predicted_rate_usd_per_tonne"], res["lower_usd_per_tonne"], res["upper_usd_per_tonne"], _f(res["predicted_total_usd"], 0), res["transit_days"], res["delay_risk_pct"], res["availability_days"],
        best["charter"].lower(), best["vessel"], rec["profile_label"], rec["policy_version"], ", exploration choice" if rec["exploration"] else "", why, opts, infeas or "none", rec["season"]["text"],
        ex["base_value"], tops, res["context"]["month_used"], cx["bdi"]["value"], cx["usd_inr"]["value"], cx["benchmark"]["label"], cx["benchmark"]["value"], i["destination"], cx["port"]["monthly_mt"], cx["port"]["utilisation_pct"], cx["port"]["waiting_days"], i["origin"], cx["trade"]["flow_kt"])
    if res.get("warnings"): t += " WARNINGS: " + " ".join(res["warnings"])
    if fb: t += " FEEDBACK: " + fb
    return {"type": "prediction", "title": "Your prediction %s (%s to %s)" % (res["id"], i["origin"], i["destination"]), "text": t, "pid": res["id"]}

def user_chunks(user):
    rows = db.query("SELECT p.public_id, p.result_json, f.used, f.satisfaction, f.actual_cost_usd_per_tonne, f.actual_transit_days, f.was_delayed, f.not_used_reason, rr.reward FROM predictions p LEFT JOIN recommendations r ON r.prediction_id=p.id LEFT JOIN feedback f ON f.recommendation_id=r.id LEFT JOIN reward_records rr ON rr.feedback_id=f.id WHERE p.user_id=%s ORDER BY p.created_at DESC, p.id DESC LIMIT 10", (user["id"],))
    out = []
    for r in rows:
        fb = None
        if r["used"] is not None:
            fb = ("recommendation used, satisfaction %s of 5, actual cost %s, actual transit %s days, delayed %s, reward %s." % (r["satisfaction"], "$%.2f/t" % r["actual_cost_usd_per_tonne"] if r["actual_cost_usd_per_tonne"] else "not given", r["actual_transit_days"] or "not given", "yes" if r["was_delayed"] else "no", r["reward"])) if r["used"] else "recommendation not used (%s)." % (r["not_used_reason"] or "no reason given")
        out.append(prediction_chunk(unj(r["result_json"], {}), fb))
    st = rl_service.status_for_user(user["id"])
    out.append({"type": "rl", "title": "Reinforcement learning status", "text": "%s Pending reward records awaiting a validated update: %d (minimum %d needed). Exploration rate %.0f%%. Reward rule: %s. You have given feedback on %d recommendations (%d used)." % (
        st["statement"], st["pending_rewards"], st["min_samples"], st["epsilon"] * 100, st["reward_formula"], st["mine"]["feedback_given"], st["mine"]["used"])})
    return out

PRONOUN = re.compile(r"\b(this|that|my|last|latest|recent|just|these|current)\b|recommend|vessel|shipment|prediction|estimate|why", re.I)
OUT_OF_SCOPE = re.compile(r"\b(weather|stock|bitcoin|crypto|prime minister|president|football|cricket|recipe|movie|joke|poem|capital of|translate|news)\b", re.I)

def retrieve(user, question, prediction_id=None, k=6):
    chunks = static_chunks() + model_chunks() + user_chunks(user)
    forced = []
    preds = [c for c in chunks if c["type"] == "prediction"]
    if prediction_id:
        forced = [c for c in preds if c.get("pid") == prediction_id]
    elif preds and PRONOUN.search(question): forced = preds[:1]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    M = vec.fit_transform([c["title"] + " " + c["text"] for c in chunks]); q = vec.transform([question])
    sims = (M @ q.T).toarray().ravel(); order = np.argsort(-sims)
    picked = list(forced); ids = {id(c) for c in picked}
    best = float(sims[order[0]]) if len(order) else 0.0
    for i in order:
        if len(picked) >= k: break
        if sims[i] >= 0.05 and id(chunks[i]) not in ids: picked.append(chunks[i]); ids.add(id(chunks[i]))
    return picked, best, bool(forced), bool(preds)

NO_INFO = "I don't have that information in the FreightX AI project data (the six datasets, the trained models, your saved predictions and feedback, and the documented rules). I only answer from those sources, so I won't guess."

def answer(user, message, prediction_id=None):
    from Backend.services import audit_service
    msg = message.strip()
    history = [{"role": r["role"], "content": r["content"]} for r in reversed(db.query("SELECT role, content FROM chat_messages WHERE user_id=%s ORDER BY id DESC LIMIT 6", (user["id"],)))]
    picked, best, had_forced, has_preds = retrieve(user, msg, prediction_id)
    if OUT_OF_SCOPE.search(msg) and best < 0.15 and not had_forced:
        return {"answer": "That is outside what I can answer. I only use FreightX AI project data, not the internet. For live shipping headlines, open the Live Maritime News tab.", "sources": [], "grounded": False, "llm_used": False}
    if PRONOUN.search(msg) and re.search(r"\b(this|my|last|latest|recent)\b", msg, re.I) and not has_preds and not picked:
        return {"answer": "You have no saved predictions yet, so there is nothing for me to explain. Run a prediction in the Freight Cost Predictor first.", "sources": [], "grounded": False, "llm_used": False}
    if not picked: return {"answer": NO_INFO, "sources": [], "grounded": False, "llm_used": False}
    sources = [{"id": "S%d" % (i + 1), "title": c["title"], "type": c["type"]} for i, c in enumerate(picked)]
    if groq_service.configured():
        try:
            text = groq_service.ask(msg, picked, history); return {"answer": text, "sources": sources, "grounded": True, "llm_used": True}
        except Exception as e:
            audit_service.log("api_error", "error", user["email"], "Groq request failed: %s" % str(e)[:200])
            note = "The language model could not be reached just now, so here is the retrieved project data directly."
    else:
        note = "The Groq language model is not configured, so here is the retrieved project data directly."
    body = "\n\n".join("%s\n%s" % (c["title"], c["text"][:650] + ("..." if len(c["text"]) > 650 else "")) for c in picked[:2])
    return {"answer": note + "\n\n" + body, "sources": sources, "grounded": True, "llm_used": False}
