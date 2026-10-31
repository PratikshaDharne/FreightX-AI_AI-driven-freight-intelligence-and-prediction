from fastapi import APIRouter, Depends
from Backend.database import db, iso, unj
from Backend.dependencies import get_current_user
from Backend.schemas import FeedbackIn
from Backend.services import rl_service

router = APIRouter()

@router.get("/rl/status")
def status(user=Depends(get_current_user)): return rl_service.status_for_user(user["id"])

@router.get("/rl/queue")
def queue(user=Depends(get_current_user)):
    rows = db.query("SELECT p.public_id, p.created_at, p.origin, p.destination, p.cargo_type, p.tonnage, p.rate, r.arm, r.policy_version, r.explored, r.recommended_vessel, r.recommended_charter, r.options_json, r.trace_json, "
                    "f.used, f.satisfaction, f.actual_cost_usd_per_tonne, f.actual_transit_days, f.was_delayed, f.not_used_reason, f.created_at AS fb_at, rr.reward, rr.components_json, rr.used_in_version "
                    "FROM recommendations r JOIN predictions p ON p.id=r.prediction_id LEFT JOIN feedback f ON f.recommendation_id=r.id LEFT JOIN reward_records rr ON rr.feedback_id=f.id "
                    "WHERE r.user_id=%s ORDER BY p.created_at DESC, p.id DESC LIMIT 100", (user["id"],))
    out = []
    for r in rows:
        opts = unj(r["options_json"], []); rec = next((o for o in opts if o["vessel"] == r["recommended_vessel"] and o["charter"] == r["recommended_charter"]), {})
        fb = None
        if r["used"] is not None:
            fb = {"used": bool(r["used"]), "satisfaction": r["satisfaction"], "actual_cost_usd_per_tonne": r["actual_cost_usd_per_tonne"], "actual_transit_days": r["actual_transit_days"], "delayed": None if r["was_delayed"] is None else bool(r["was_delayed"]),
                  "not_used_reason": r["not_used_reason"], "created_at": iso(r["fb_at"]), "reward": r["reward"], "reward_components": unj(r["components_json"]), "learned": r["used_in_version"]}
        out.append({"id": r["public_id"], "created_at": iso(r["created_at"]), "origin": r["origin"], "destination": r["destination"], "cargo_type": r["cargo_type"], "tonnage": r["tonnage"],
                    "recommended_vessel": r["recommended_vessel"], "recommended_charter": r["recommended_charter"], "profile": r["arm"], "policy_version": r["policy_version"], "exploration": bool(r["explored"]), "predicted": rec,
                    "options": opts, "trace": unj(r["trace_json"], []), "feedback": fb})
    return out

@router.post("/rl/feedback/{public_id}")
def feedback(public_id: str, body: FeedbackIn, user=Depends(get_current_user)):
    return rl_service.submit_feedback(user, public_id, body.model_dump() if hasattr(body, "model_dump") else body.dict())
