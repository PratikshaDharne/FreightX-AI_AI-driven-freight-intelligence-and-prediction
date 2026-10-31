"""Reinforcement learning component: a contextual bandit (LinUCB) that chooses the recommendation *profile*
(how cost, transit time and delay risk are weighted). It learns ONLY through validated update runs on stored
reward records; until a run is accepted the active policy is the initial prior (version 0)."""
import json, math, random
import numpy as np
from fastapi import HTTPException
from Backend import config
from Backend.database import db, now, j, unj, iso

ARMS = {  # w = (cost, transit time, delay risk). The recommendation engine ranks vessels with these profiles; the RL policy learns which one to apply.
    "lowest_cost": {"label": "Lowest cost", "w": (1.0, 0.0, 0.0), "text": "minimises the expected cost to you among feasible options"},
    "lowest_risk": {"label": "Lowest risk", "w": (0.0, 0.15, 0.85), "text": "minimises delay risk among options whose cost is within %d%% of the cheapest" % round(config.RISK_PROFILE_COST_TOLERANCE * 100)},
    "balanced":    {"label": "Balanced",    "w": (config.BALANCED_WEIGHTS["cost"], config.BALANCED_WEIGHTS["time"], config.BALANCED_WEIGHTS["risk"]), "text": "balances normalised cost, transit time and delay risk with the weights %s" % ", ".join("%s %.2f" % (k, v) for k, v in config.BALANCED_WEIGHTS.items())},
}
ARM_KEYS = list(ARMS)
DIM = 8
ALPHA = 0.35
REWARD_FORMULA = "reward = 2 x weighted average(satisfaction, cost score, time score) - 1, minus 0.15 if the shipment was delayed, clipped to [-1, 1]"

def context_vector(inputs, ctx):
    f = ctx["features"]; mon = int(str(inputs["shipment_month"])[5:7])
    return [1.0, inputs["tonnage"] / 170000.0, inputs["distance_nm"] / 12000.0, f["bdi"] / 3000.0, f["port_wait_days"] / 10.0,
            1.0 if inputs["cargo_type"] == "Coking coal" else 0.0, 1.0 if inputs["cargo_type"] == "Other dry bulk" else 0.0, 1.0 if mon in (10, 11, 12) else 0.0]

def prior_params():
    return {a: {"A": np.eye(DIM).tolist(), "b": [0.0] * DIM} for a in ARM_KEYS}

def ensure_initial():
    if db.one("SELECT id FROM rl_policy_versions WHERE version=0") is None:
        db.execute("INSERT INTO rl_policy_versions (version, created_at, status, parent_version, n_samples, params_json, validation_json, note, triggered_by) VALUES (0,%s,'active',NULL,0,%s,NULL,%s,'system')",
                   (now(), j(prior_params()), "Initial prior policy. No learning from feedback has been applied."))

def active():
    r = db.one("SELECT * FROM rl_policy_versions WHERE status='active' ORDER BY version DESC LIMIT 1")
    if r is None: ensure_initial(); r = db.one("SELECT * FROM rl_policy_versions WHERE version=0")
    r["params"] = unj(r["params_json"]); return r

def scores(params, x):
    x = np.array(x); out = []
    for a in ARM_KEYS:
        A = np.array(params[a]["A"]); b = np.array(params[a]["b"]); Ai = np.linalg.inv(A)
        theta = Ai @ b; out.append((float(theta @ x), float(ALPHA * math.sqrt(max(0.0, x @ Ai @ x)))))
    return out

def greedy_arm(params, x, explore_bonus=True):
    s = scores(params, x); vals = [m + (u if explore_bonus else 0.0) for m, u in s]
    return ARM_KEYS[int(np.argmax(vals))]

def select_arm(x):
    """epsilon-greedy over LinUCB scores; returns (arm, propensity, explored, policy_version, detail)."""
    pol = active(); g = greedy_arm(pol["params"], x); K = len(ARM_KEYS); eps = config.RL_EPSILON
    if random.random() < eps:
        arm = random.choice(ARM_KEYS); explored = arm != g
    else:
        arm, explored = g, False
    p = eps / K + ((1 - eps) if arm == g else 0.0)
    return arm, p, explored, pol["version"], {"greedy_arm": g, "epsilon": eps}

# ---------------- rewards ----------------
def compute_reward(fb, option):
    """fb: feedback dict (used=1). option: predicted values of the vessel actually used."""
    comp = {}; w = {}
    if fb.get("satisfaction") is not None: comp["satisfaction"] = (fb["satisfaction"] - 1) / 4.0; w["satisfaction"] = 0.5
    if fb.get("actual_cost_usd_per_tonne") is not None and option and option.get("rate"):
        e = (fb["actual_cost_usd_per_tonne"] - option["rate"]) / option["rate"]; comp["cost"] = max(0.0, min(1.0, 1 - 2.5 * max(0.0, e))); w["cost"] = 0.25
    if fb.get("actual_transit_days") is not None and option and option.get("transit_days"):
        e = (fb["actual_transit_days"] - option["transit_days"]) / option["transit_days"]; comp["time"] = max(0.0, min(1.0, 1 - 2.5 * max(0.0, e))); w["time"] = 0.25
    if not comp: return None, {}
    avg = sum(comp[k] * w[k] for k in comp) / sum(w[k] for k in comp)
    r = 2 * avg - 1
    pen = 0.15 if fb.get("delayed") else 0.0
    r = max(-1.0, min(1.0, r - pen))
    return round(r, 4), {"components": {k: round(v, 3) for k, v in comp.items()}, "weights": w, "delay_penalty": pen, "formula": REWARD_FORMULA}

def submit_feedback(user, public_id, body):
    row = db.one("SELECT r.*, p.public_id FROM recommendations r JOIN predictions p ON p.id=r.prediction_id WHERE p.public_id=%s AND r.user_id=%s", (public_id, user["id"]))
    if not row: raise HTTPException(status_code=404, detail="Recommendation not found.")
    if db.one("SELECT id FROM feedback WHERE recommendation_id=%s", (row["id"],)): raise HTTPException(status_code=409, detail="Feedback was already submitted for this recommendation.")
    used = bool(body.get("used"))
    sat = body.get("satisfaction"); cost = body.get("actual_cost_usd_per_tonne"); days = body.get("actual_transit_days")
    if used:
        if sat is None or not (1 <= int(sat) <= 5): raise HTTPException(status_code=422, detail="Choose a satisfaction rating from 1 to 5.")
        sat = int(sat)
        for name, v, hi in (("Actual cost", cost, 1000), ("Actual transit days", days, 200)):
            if v is not None and not (0 < float(v) <= hi): raise HTTPException(status_code=422, detail="%s must be between 0 and %s." % (name, hi))
    else:
        sat = cost = days = None
    vessel = body.get("actual_vessel") or row["recommended_vessel"]; charter = body.get("actual_charter") or row["recommended_charter"]
    delayed = body.get("delayed")
    fid = db.execute("INSERT INTO feedback (recommendation_id,user_id,created_at,used,not_used_reason,satisfaction,actual_cost_usd_per_tonne,actual_transit_days,was_delayed,actual_vessel,actual_charter,comments) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (row["id"], user["id"], now(), 1 if used else 0, (body.get("not_used_reason") or None) if not used else None, sat, cost, days, None if delayed is None else (1 if delayed else 0), vessel if used else None, charter if used else None, (body.get("comments") or None)))
    reward = None; comp = None
    if used:
        opts = unj(row["options_json"], []); opt = next((o for o in opts if o["vessel"] == vessel and o["charter"] == charter), None) or next((o for o in opts if o["vessel"] == vessel), None)
        reward, comp = compute_reward({"satisfaction": sat, "actual_cost_usd_per_tonne": cost, "actual_transit_days": days, "delayed": delayed}, opt)
        if reward is not None:
            db.execute("INSERT INTO reward_records (feedback_id,recommendation_id,user_id,created_at,arm,reward,components_json,used_in_version) VALUES (%s,%s,%s,%s,%s,%s,%s,NULL)", (fid, row["id"], user["id"], now(), row["arm"], reward, j(comp)))
    return {"feedback_id": fid, "used": used, "reward": reward, "reward_components": comp,
            "learning_note": "Saved. This reward is stored and will only influence future recommendations after the owner runs a validated learning update." if reward is not None else "Saved. No reward is recorded when a recommendation was not used."}

# ---------------- validated learning ----------------
def _fit(params, samples):
    p = json.loads(json.dumps(params))
    for s in samples:
        x = np.array(s["x"]); a = s["arm"]
        p[a]["A"] = (np.array(p[a]["A"]) + np.outer(x, x)).tolist(); p[a]["b"] = (np.array(p[a]["b"]) + s["r"] * x).tolist()
    return p

def _snips(params, samples):
    num = den = 0.0; matched = 0
    for s in samples:
        if greedy_arm(params, s["x"], explore_bonus=False) == s["arm"]:
            w = 1.0 / max(s["p"], 1e-6); num += w * s["r"]; den += w; matched += 1
    return (num / den if den > 0 else None), matched

def run_learning_update(owner_email):
    ensure_initial(); cur = active()
    rows = db.query("SELECT rr.id AS rid, rr.reward, rr.arm, r.context_json, r.propensity, rr.created_at FROM reward_records rr JOIN recommendations r ON r.id=rr.recommendation_id WHERE rr.used_in_version IS NULL AND r.profile_source='policy' ORDER BY rr.created_at, rr.id")
    n = len(rows); nxt = (db.one("SELECT MAX(version) AS v FROM rl_policy_versions")["v"] or 0) + 1
    def record(status, note, val, params=None, consumed=False):
        db.execute("INSERT INTO rl_policy_versions (version,created_at,status,parent_version,n_samples,params_json,validation_json,note,triggered_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   (nxt, now(), status, cur["version"], n, j(params if params is not None else cur["params"]), j(val), note, owner_email))
    if n < config.RL_MIN_SAMPLES:
        val = {"reason": "not_enough_samples", "new_rewards": n, "required": config.RL_MIN_SAMPLES}
        record("rejected", "Not enough new reward records (%d of %d required). No update applied." % (n, config.RL_MIN_SAMPLES), val)
        return {"applied": False, "message": "Not enough new feedback yet: %d of %d reward records. No update was applied." % (n, config.RL_MIN_SAMPLES), "validation": val, "policy_version": cur["version"]}
    S = [{"x": unj(r["context_json"])["x"], "arm": r["arm"], "p": r["propensity"], "r": r["reward"], "id": r["rid"]} for r in rows]
    cut = int(len(S) * 0.75); train, hold = S[:cut], S[cut:]
    cand = _fit(cur["params"], train)
    est_c, m_c = _snips(cand, hold); est_b, m_b = _snips(cur["params"], hold)
    val = {"method": "Self-normalised inverse propensity scoring on a chronological 25% hold-out", "train_samples": len(train), "holdout_samples": len(hold),
           "candidate_estimate": None if est_c is None else round(est_c, 4), "current_estimate": None if est_b is None else round(est_b, 4), "candidate_matched": m_c, "current_matched": m_b,
           "required_improvement": config.RL_MIN_IMPROVEMENT, "min_matched": 3}
    ok = est_c is not None and est_b is not None and m_c >= 3 and m_b >= 3 and est_c >= est_b + config.RL_MIN_IMPROVEMENT
    if not ok:
        why = "Hold-out evidence is too thin to compare the policies." if (est_c is None or est_b is None or m_c < 3 or m_b < 3) else "The candidate policy did not beat the current policy on hold-out data."
        val["decision"] = "rejected"; record("rejected", why + " Active policy unchanged.", val)
        return {"applied": False, "message": why + " The active policy was not changed.", "validation": val, "policy_version": cur["version"]}
    final = _fit(cur["params"], S); val["decision"] = "accepted"
    db.execute("UPDATE rl_policy_versions SET status='archived' WHERE status='active'")
    record("active", "Learning update applied from %d reward records." % n, val, final)
    for s in S: db.execute("UPDATE reward_records SET used_in_version=%s WHERE id=%s", (nxt, s["id"]))
    return {"applied": True, "message": "Policy version %d is now active (validated on hold-out data)." % nxt, "validation": val, "policy_version": nxt}

# ---------------- reporting ----------------
def status_for_user(user_id):
    pol = active(); applied = db.one("SELECT COUNT(*) AS c FROM rl_policy_versions WHERE status='active' AND version>0")["c"]
    pending = db.one("SELECT COUNT(*) AS c FROM reward_records WHERE used_in_version IS NULL")["c"]
    mine = db.one("SELECT COUNT(*) AS n, SUM(used) AS used, AVG(satisfaction) AS sat FROM feedback WHERE user_id=%s", (user_id,))
    rew = db.one("SELECT AVG(reward) AS r, COUNT(*) AS n FROM reward_records WHERE user_id=%s", (user_id,))
    txt = ("The active policy is the initial prior (version 0). No learning update has been applied yet, so recommendations do not yet reflect feedback." if pol["version"] == 0
           else "Policy version %d is active. It was produced by a validated learning update on stored reward records." % pol["version"])
    return {"policy_version": pol["version"], "policy_note": pol["note"], "learning_updates_applied": applied, "pending_rewards": pending, "min_samples": config.RL_MIN_SAMPLES, "epsilon": config.RL_EPSILON,
            "statement": txt, "reward_formula": REWARD_FORMULA, "arms": [{"key": k, "label": v["label"], "text": v["text"], "weights": {"cost": v["w"][0], "time": v["w"][1], "risk": v["w"][2]}} for k, v in ARMS.items()],
            "mine": {"feedback_given": int(mine["n"] or 0), "used": int(mine["used"] or 0), "avg_satisfaction": None if mine["sat"] is None else round(mine["sat"], 2),
                     "avg_reward": None if rew["r"] is None else round(rew["r"], 3), "rewards": int(rew["n"] or 0)}}
