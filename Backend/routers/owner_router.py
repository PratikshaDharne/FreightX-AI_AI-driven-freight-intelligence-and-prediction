from fastapi import APIRouter, Depends
from Backend.dependencies import require_owner
from Backend.schemas import StatusIn
from Backend.services import owner_service as o, rl_service, audit_service

router = APIRouter(prefix="/owner")

@router.get("/overview")
def overview(owner=Depends(require_owner)): return o.overview()
@router.get("/users")
def users(owner=Depends(require_owner)): return o.users()
@router.patch("/users/{uid}/status")
def status(uid: int, body: StatusIn, owner=Depends(require_owner)): return o.set_status(owner, uid, body.status)
@router.get("/users/{uid}/activity")
def activity(uid: int, owner=Depends(require_owner)): return o.activity(uid)
@router.get("/model-monitoring")
def monitoring(owner=Depends(require_owner)): return o.monitoring()
@router.get("/datasets")
def datasets(owner=Depends(require_owner)): return o.datasets()
@router.get("/rl")
def rl(owner=Depends(require_owner)): return o.rl_analytics()
@router.post("/rl/learn")
def learn(owner=Depends(require_owner)):
    res = rl_service.run_learning_update(owner["email"]); audit_service.log("rl_update", "info" if res["applied"] else "warning", owner["email"], res["message"][:300]); return res
@router.get("/analytics")
def analytics(owner=Depends(require_owner)): return o.platform()
@router.get("/data-sources")
def sources(owner=Depends(require_owner)): return o.data_sources()
@router.get("/logs")
def logs(owner=Depends(require_owner)): return o.logs()
@router.get("/config")
def config_(owner=Depends(require_owner)): return o.config_view()
