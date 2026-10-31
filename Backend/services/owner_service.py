import os, json, statistics, datetime as dt
from fastapi import HTTPException
from Backend import config
from Backend.database import db, now, iso, unj
from Backend.ml.domain import ORIGINS
from Backend.services import model_loader, rl_service, news_service, groq_service, audit_service
from Backend.services.data_store import store

def _days(n):
    return [(dt.datetime.utcnow() - dt.timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n - 1, -1, -1)]
def _lab(d): return d[8:10] + "/" + d[5:7]
def _pct(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(len(v) * p))] if v else 0

def overview():
    week = (dt.datetime.utcnow() - dt.timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S"); two = (dt.datetime.utcnow() - dt.timedelta(days=14)).strftime("%Y-%m-%d %H:%M:%S")
    c = lambda sql, p=(): db.one(sql, p)["c"]
    days = _days(30); rows = db.query("SELECT SUBSTR(created_at,1,10) AS d, COUNT(*) AS c FROM predictions WHERE created_at >= %s GROUP BY SUBSTR(created_at,1,10)", (days[0] + " 00:00:00",)); m = {r["d"]: r["c"] for r in rows}
    return {"total_users": c("SELECT COUNT(*) AS c FROM users WHERE role='user'"), "active_users": c("SELECT COUNT(*) AS c FROM users WHERE role='user' AND status='active' AND last_login >= %s", (two,)),
            "new_registrations_7d": c("SELECT COUNT(*) AS c FROM users WHERE role='user' AND created_at >= %s", (week,)), "disabled_users": c("SELECT COUNT(*) AS c FROM users WHERE status='disabled'"),
            "total_predictions": c("SELECT COUNT(*) AS c FROM predictions"), "feedback_total": c("SELECT COUNT(*) AS c FROM feedback"), "policy_version": rl_service.active()["version"],
            "predictions_series": {"labels": [_lab(d) for d in days], "values": [m.get(d, 0) for d in days]},
            "recent_users": [_user(u) for u in db.query("SELECT * FROM users WHERE role='user' ORDER BY created_at DESC, id DESC LIMIT 5")],
            "events": _logs(8)}

def _user(u):
    n = db.one("SELECT COUNT(*) AS c FROM predictions WHERE user_id=%s", (u["id"],))["c"]
    return {"id": u["id"], "full_name": u["full_name"], "email": u["email"], "role": u["role"], "status": u["status"], "created_at": iso(u["created_at"]), "last_login": iso(u["last_login"]), "pred_count": n}

def users(): return [_user(u) for u in db.query("SELECT * FROM users ORDER BY created_at DESC, id DESC")]

def set_status(owner, uid, status):
    if status not in ("active", "disabled"): raise HTTPException(status_code=422, detail="Status must be active or disabled.")
    u = db.one("SELECT * FROM users WHERE id=%s", (uid,))
    if not u: raise HTTPException(status_code=404, detail="User not found.")
    if u["role"] == "owner": raise HTTPException(status_code=403, detail="The owner account cannot be changed.")
    db.execute("UPDATE users SET status=%s WHERE id=%s", (status, uid))
    audit_service.log("admin_action", "warning", owner["email"], "%s %s" % ("Disabled" if status == "disabled" else "Reactivated", u["email"]))
    return _user(db.one("SELECT * FROM users WHERE id=%s", (uid,)))

def activity(uid):
    u = db.one("SELECT email FROM users WHERE id=%s", (uid,))
    if not u: raise HTTPException(status_code=404, detail="User not found.")
    return [_log(r) for r in db.query("SELECT * FROM audit_logs WHERE user_email=%s ORDER BY id DESC LIMIT 15", (u["email"],))]

def _log(r): return {"id": r["id"], "time": iso(r["created_at"]), "type": r["type"], "level": r["level"], "user": r["user_email"], "message": r["message"]}
def _logs(n): return [_log(r) for r in db.query("SELECT * FROM audit_logs ORDER BY id DESC LIMIT %s", (n,))]
def logs(): return _logs(500)

def monitoring():
    st = model_loader.load(); card = st["card"] or {}; days = _days(14)
    rows = db.query("SELECT SUBSTR(created_at,1,10) AS d, latency_ms FROM predictions WHERE created_at >= %s AND latency_ms IS NOT NULL", (days[0] + " 00:00:00",))
    by = {}
    for r in rows: by.setdefault(r["d"], []).append(r["latency_ms"])
    tot = db.one("SELECT COUNT(*) AS c FROM predictions")["c"]; failed = db.one("SELECT COUNT(*) AS c FROM audit_logs WHERE type='prediction_failed'")["c"]; errs = db.one("SELECT COUNT(*) AS c FROM audit_logs WHERE type='api_error'")["c"]
    return {"model": {"name": card.get("name"), "version": card.get("version"), "algorithm": card.get("selected_model"), "status": st["status"], "error": st["error"], "loaded_at": iso(st["loaded_at"]),
                      "dataset": card.get("training_file"), "dataset_rows": (card.get("rows") or {}).get("total"), "dataset_version": card.get("period"), "provenance": card.get("data_provenance"), "split": card.get("split")},
            "metrics": card.get("test_metrics"), "interval": card.get("interval"), "transit_metrics": (card.get("transit_metrics") or {}).get("test"), "risk_metrics": card.get("risk_metrics"),
            "candidates": [{"name": k, "rmse": v["val"]["rmse"], "mae": v["val"]["mae"], "r2": v["val"]["r2"]} for k, v in (card.get("candidates") or {}).items()],
            "latency": {"labels": [_lab(d) for d in days], "p50": [round(_pct(by.get(d, []), .5), 1) for d in days], "p95": [round(_pct(by.get(d, []), .95), 1) for d in days], "has_data": bool(rows)},
            "counts": {"total_predictions": tot, "failed_predictions": failed, "model_errors": errs, "success_rate": round(tot / (tot + failed) * 100, 1) if tot + failed else None},
            "versions": [{"version": card.get("version"), "created": iso(card.get("trained_at")), "status": "active", "note": "%s, trained on %s rows" % (card.get("selected_model"), (card.get("rows") or {}).get("total"))}] if card else [],
            "feature_importance": [{"label": i["label"], "dataset": i["dataset"], "value": i["importance"]} for i in card.get("feature_importance", [])],
            "all_models": [{"key": k, "target": v["target"], "selected": v["selected"], "test": v["test"]} for k, v in (card.get("models") or {}).items()], "intervals": card.get("intervals")}

def datasets():
    card = model_loader.load()["card"] or {}
    vp = os.path.join(config.ARTIFACT_DIR, "validation_report.json"); val = json.load(open(vp)) if os.path.exists(vp) else None
    return {"provenance": card.get("data_provenance"), "validation": ({"passed": val["passed"], "checks": len(val["checks"]), "warnings": val["warnings"], "validated_at": val["validated_at"], "failed": [c["check"] for c in val["checks"] if not c["passed"]]} if val else None), "scope": card.get("scope"), "lags": card.get("feature_lags_months"), "data_prep": card.get("data_prep"), "items": store().datasets_info(), "features": card.get("features", []), "groups": [{"key": k, **v} for k, v in (card.get("groups") or {}).items()]}

def rl_analytics():
    c = lambda sql, p=(): db.one(sql, p)
    r = c("SELECT COUNT(*) AS n FROM recommendations")["n"]; f = c("SELECT COUNT(*) AS n, SUM(used) AS used, AVG(satisfaction) AS sat FROM feedback")
    rew = c("SELECT COUNT(*) AS n, AVG(reward) AS a, SUM(CASE WHEN used_in_version IS NULL THEN 1 ELSE 0 END) AS pending FROM reward_records")
    by_arm = [{"arm": a, "label": rl_service.ARMS[a]["label"], "recommendations": 0, "rewards": 0, "avg_reward": None} for a in rl_service.ARM_KEYS]
    for row in db.query("SELECT arm, COUNT(*) AS n FROM recommendations GROUP BY arm"):
        for x in by_arm:
            if x["arm"] == row["arm"]: x["recommendations"] = row["n"]
    for row in db.query("SELECT arm, COUNT(*) AS n, AVG(reward) AS a FROM reward_records GROUP BY arm"):
        for x in by_arm:
            if x["arm"] == row["arm"]: x["rewards"], x["avg_reward"] = row["n"], round(row["a"], 3)
    sat = {i: 0 for i in range(1, 6)}
    for row in db.query("SELECT satisfaction, COUNT(*) AS n FROM feedback WHERE satisfaction IS NOT NULL GROUP BY satisfaction"): sat[int(row["satisfaction"])] = row["n"]
    vers = [{"version": v["version"], "status": v["status"], "created_at": iso(v["created_at"]), "n_samples": v["n_samples"], "note": v["note"], "triggered_by": v["triggered_by"], "validation": unj(v["validation_json"])} for v in db.query("SELECT * FROM rl_policy_versions ORDER BY version DESC")]
    recent = [{"time": iso(x["created_at"]), "user": x["email"], "used": bool(x["used"]), "satisfaction": x["satisfaction"], "reward": x["reward"], "arm": x["arm"]} for x in db.query("SELECT f.created_at, u.email, f.used, f.satisfaction, rr.reward, r.arm FROM feedback f JOIN users u ON u.id=f.user_id JOIN recommendations r ON r.id=f.recommendation_id LEFT JOIN reward_records rr ON rr.feedback_id=f.id ORDER BY f.id DESC LIMIT 10")]
    st = rl_service.status_for_user(0)
    return {"recommendations": r, "feedback": f["n"], "used": int(f["used"] or 0), "usage_rate": round((f["used"] or 0) / f["n"] * 100, 1) if f["n"] else None, "avg_satisfaction": None if f["sat"] is None else round(f["sat"], 2),
            "rewards": rew["n"], "avg_reward": None if rew["a"] is None else round(rew["a"], 3), "pending_rewards": int(rew["pending"] or 0), "min_samples": config.RL_MIN_SAMPLES, "epsilon": config.RL_EPSILON,
            "explored": c("SELECT COUNT(*) AS n FROM recommendations WHERE explored=1")["n"], "by_arm": by_arm, "satisfaction": sat, "versions": vers, "recent": recent,
            "active_version": rl_service.active()["version"], "learning_updates_applied": st["learning_updates_applied"], "statement": st["statement"], "reward_formula": rl_service.REWARD_FORMULA}

def platform():
    rows = db.query("SELECT rate, transport_mode, origin, destination, user_id, SUBSTR(created_at,1,10) AS d FROM predictions")
    rates = [r["rate"] for r in rows]; bm, br = {}, {}
    for r in rows:
        bm.setdefault(r["transport_mode"], []).append(r["rate"]); br.setdefault(r["origin"] + " \u2192 " + r["destination"], []).append(r["rate"])
    days = _days(30); au = {}
    for r in rows: au.setdefault(r["d"], set()).add(r["user_id"])
    for r in db.query("SELECT SUBSTR(a.created_at,1,10) AS d, u.id AS uid FROM audit_logs a JOIN users u ON u.email=a.user_email WHERE a.type='auth_login'"): au.setdefault(r["d"], set()).add(r["uid"])
    months = {}
    for r in rows: months[r["d"][:7]] = months.get(r["d"][:7], 0) + 1
    feats = {}
    for r in db.query("SELECT message, COUNT(*) AS n FROM audit_logs WHERE type='feature_use' GROUP BY message"): feats[r["message"]] = r["n"]
    return {"total_predictions": len(rows), "stats": {"mean": round(statistics.mean(rates), 2) if rates else None, "median": round(statistics.median(rates), 2) if rates else None, "p90": round(_pct(rates, .9), 2) if rates else None, "users": db.one("SELECT COUNT(*) AS c FROM users WHERE role='user'")["c"]},
            "by_mode": [{"label": k, "avg_rate": round(statistics.mean(v), 2), "count": len(v)} for k, v in sorted(bm.items(), key=lambda x: -statistics.mean(x[1]))],
            "top_routes": [{"label": k, "avg_rate": round(statistics.mean(v), 2), "count": len(v)} for k, v in sorted(br.items(), key=lambda x: -statistics.mean(x[1]))[:6]],
            "volume": {"labels": sorted(months), "values": [months[k] for k in sorted(months)]}, "active_users": {"labels": [_lab(d) for d in days], "values": [len(au.get(d, ())) for d in days]},
            "features": [{"label": k, "value": v} for k, v in sorted(feats.items(), key=lambda x: -x[1])]}

def data_sources():
    st = model_loader.load(); out = []
    out.append({"name": "MySQL database" if config.DB_BACKEND == "mysql" else "Local SQLite database", "kind": "database", "status": "ok" if db.ping() else "error", "detail": "%s@%s/%s" % (config.DB_USER, config.DB_HOST, config.DB_NAME) if config.DB_BACKEND == "mysql" else config.SQLITE_PATH})
    out.append({"name": "Prediction model", "kind": "model", "status": "ok" if st["status"] == "loaded" else "error", "detail": ("%s %s" % (st["card"]["name"], st["card"]["version"])) if st["card"] else (st["error"] or "not loaded")})
    out.append({"name": "Groq language model (Xkai)", "kind": "llm", "status": "ok" if groq_service.configured() else "degraded", "detail": ("Model %s. Receives only retrieved project data." % config.GROQ_MODEL) if groq_service.configured() else "GROQ_API_KEY is not set: Xkai shows retrieved project data without a generated explanation."})
    for d in store().datasets_info(): out.append({"name": d["id"] + ": " + d["file"], "kind": "dataset", "status": "ok", "detail": "%s rows, %s to %s" % (format(d["rows"], ","), d["from"], d["to"])})
    for s in news_service.sources_status(): out.append({"name": s["name"], "kind": "news", "status": s["status"], "detail": s["error"] or ("%d items. Last refreshed %s" % (s["items"], s["last_ok_at"]) if s["last_ok_at"] else "Not fetched yet"), "last_ok_at": s["last_ok_at"], "url": s["url"]})
    return out

def config_view():
    st = model_loader.load()
    return {"items": [{"key": "Database", "value": ("MySQL %s:%s/%s" % (config.DB_HOST, config.DB_PORT, config.DB_NAME)) if config.DB_BACKEND == "mysql" else "SQLite (local test mode)"}, {"key": "Token lifetime", "value": "%d hours" % config.TOKEN_HOURS},
                    {"key": "Model version", "value": (st["card"] or {}).get("version", "not loaded")}, {"key": "Groq model", "value": config.GROQ_MODEL + (" (key set)" if config.GROQ_API_KEY else " (no key)")},
                    {"key": "RL exploration rate", "value": str(config.RL_EPSILON)}, {"key": "RL minimum samples", "value": str(config.RL_MIN_SAMPLES)}, {"key": "News refresh", "value": "every %d minutes" % config.NEWS_TTL_MINUTES}],
            "health": [{"service": "Database", "status": "ok" if db.ping() else "error", "detail": config.DB_BACKEND}, {"service": "Prediction model", "status": "ok" if st["status"] == "loaded" else "error", "detail": st["error"] or "loaded"},
                       {"service": "Groq", "status": "ok" if config.GROQ_API_KEY else "degraded", "detail": "configured" if config.GROQ_API_KEY else "no API key"}]}
