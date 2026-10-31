from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from Backend import config
from Backend.dependencies import get_current_user
from Backend.schemas import PredictIn
from Backend.services import prediction_service as ps, report_service, rl_service
from Backend.services.data_store import store

router = APIRouter()

@router.get("/meta/options")
def options(user=Depends(get_current_user)):
    o = store().options(); o["lineage"] = config.LINEAGE; return o

@router.get("/context")
def context(origin: str, destination: str, cargo_type: str, month: str, user=Depends(get_current_user)):
    ds = store()
    from Backend.ml.domain import ORIGIN_BY_ID, PORT_BY_ID, CARGO_TYPES, distance_nm
    if origin not in ORIGIN_BY_ID or destination not in PORT_BY_ID or cargo_type not in CARGO_TYPES: raise HTTPException(status_code=422, detail="Unknown origin, destination or cargo type.")
    c = ds.context(origin, destination, cargo_type, month)
    return {"month_requested": c["month_requested"], "month_used": c["month_used"], "fallback": c["fallback"], "stale_months": c["stale_months"], "forecast_cutoff": c["forecast_cutoff"], "latest_data_month": c["latest_data_month"], "observations": c["observations"], "dataset_range": c["dataset_range"], "display": c["display"], "distance_nm": distance_nm(origin, destination)}

@router.post("/predict")
def predict(body: PredictIn, user=Depends(get_current_user)):
    return ps.predict(user, body.model_dump() if hasattr(body, "model_dump") else body.dict())

@router.get("/predictions")
def predictions(user=Depends(get_current_user)): return ps.list_predictions(user)

@router.get("/predictions/{public_id}")
def one(public_id: str, user=Depends(get_current_user)): return ps.get_prediction(user, public_id)

@router.get("/predictions/{public_id}/report.pdf")
def report_pdf(public_id: str, user=Depends(get_current_user)):
    r = ps.get_prediction(user, public_id)
    return Response(content=report_service.build_pdf(r, user["full_name"]), media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="freightx-prediction-%s.pdf"' % public_id})

@router.get("/predictions/{public_id}/report.csv")
def report_csv(public_id: str, user=Depends(get_current_user)):
    r = ps.get_prediction(user, public_id)
    return Response(content=report_service.build_csv(r, user["full_name"]), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="freightx-prediction-%s.csv"' % public_id})

@router.get("/dashboard/summary")
def summary(user=Depends(get_current_user)): return ps.summary(user)

@router.get("/model/info")
def model_info(user=Depends(get_current_user)): return ps.model_info()

@router.get("/analytics/user")
def analytics(user=Depends(get_current_user), from_: Optional[str] = Query(None, alias="from"), to: Optional[str] = None, route: Optional[str] = None, cargo: Optional[str] = None, mode: Optional[str] = None):
    return store().analytics({"from": from_, "to": to, "route": route, "cargo": cargo, "mode": mode})
