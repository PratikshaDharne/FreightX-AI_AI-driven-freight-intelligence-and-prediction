from typing import Optional
from fastapi import APIRouter, Depends
from Backend.dependencies import get_current_user
from Backend.services import ds_service

router = APIRouter(prefix="/ds")

@router.get("/report")
def report(user=Depends(get_current_user)): return ds_service.report()

@router.get("/whatif")
def whatif(origin: str, destination: str, cargo_type: str, vessel_type: str, tonnage: float, month: str, variable: str, transport_mode: Optional[str] = None, charter_type: Optional[str] = None,
           annual_volume_t: Optional[float] = None, user=Depends(get_current_user)):
    return ds_service.what_if(dict(origin=origin, destination=destination, cargo_type=cargo_type, vessel_type=vessel_type, tonnage=tonnage, month=month, variable=variable, transport_mode=transport_mode, charter_type=charter_type, annual_volume_t=annual_volume_t))

@router.get("/planner")
def planner(origin: str, destination: str, cargo_type: str, vessel_type: str, tonnage: float, transport_mode: Optional[str] = None, annual_volume_t: Optional[float] = None, user=Depends(get_current_user)):
    return ds_service.planner(dict(origin=origin, destination=destination, cargo_type=cargo_type, vessel_type=vessel_type, tonnage=tonnage, month="2024-06", transport_mode=transport_mode, annual_volume_t=annual_volume_t))
