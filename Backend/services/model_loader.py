"""Loads the trained model artifact once. Exposes load status for the owner dashboard."""
import os, json, threading, datetime as dt
import joblib, pandas as pd
from Backend import config
from Backend.ml.features import RAW

_state = {"models": None, "card": None, "background": None, "status": "not_loaded", "error": None, "loaded_at": None}
_lock = threading.Lock()

def load(force=False):
    with _lock:
        if _state["models"] is not None and not force: return _state
        try:
            card_p = os.path.join(config.ARTIFACT_DIR, "model_card.json")
            with open(card_p) as f: card = json.load(f)
            _state["models"] = joblib.load(os.path.join(config.ARTIFACT_DIR, "freightx_v2_models.joblib"))
            _state["background"] = pd.read_csv(os.path.join(config.ARTIFACT_DIR, "background_sample.csv"))[RAW + ["annual_volume_ratio"]]
            _state["card"], _state["status"], _state["error"] = card, "loaded", None
            _state["loaded_at"] = dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        except Exception as e:
            _state.update(models=None, status="error", error="%s: %s" % (type(e).__name__, e))
        return _state

def get():
    s = load()
    if s["models"] is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="The prediction model is not loaded (%s). Run: python -m Backend.ml.train_model" % (s["error"] or "no artifact"))
    return s

def status(): return {k: _state[k] for k in ("status", "error", "loaded_at")}
