from typing import Optional
from pydantic import BaseModel

class RegisterIn(BaseModel):
    full_name: str
    email: str
    password: str

class LoginIn(BaseModel):
    email: str
    password: str

class ProfileIn(BaseModel):
    full_name: str

class PasswordIn(BaseModel):
    current_password: str
    new_password: str

class PredictIn(BaseModel):
    origin: str
    destination: str
    distance_nm: float
    cargo_type: str
    tonnage: float
    vessel_type: str
    transport_mode: str
    shipment_month: str
    bdi: float
    usd_inr: float
    charter_type: str = "Voyage charter"
    annual_volume_t: Optional[float] = None
    profile: Optional[str] = "auto"
    required_arrival: Optional[str] = None
    max_budget_usd_t: Optional[float] = None
    max_delay_risk_pct: Optional[float] = None
    procurement_usd_t: Optional[float] = None
    cargo_grade: Optional[str] = None

class FeedbackIn(BaseModel):
    used: bool
    satisfaction: Optional[int] = None
    actual_cost_usd_per_tonne: Optional[float] = None
    actual_transit_days: Optional[float] = None
    delayed: Optional[bool] = None
    actual_vessel: Optional[str] = None
    actual_charter: Optional[str] = None
    not_used_reason: Optional[str] = None
    comments: Optional[str] = None

class ChatIn(BaseModel):
    message: str
    prediction_id: Optional[str] = None

class StatusIn(BaseModel):
    status: str

class UsageIn(BaseModel):
    feature: str
