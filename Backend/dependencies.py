from typing import Optional
from fastapi import Header, HTTPException, Depends
from Backend.database import db
from Backend.security import decode_token

PUBLIC_FIELDS = "id, full_name, email, role, status, created_at, last_login"

def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Please sign in.")
    try:
        data = decode_token(authorization.split(" ", 1)[1])
        uid = int(data["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    u = db.one("SELECT * FROM users WHERE id=%s", (uid,))
    if not u: raise HTTPException(status_code=401, detail="Account not found.")
    if u["status"] != "active": raise HTTPException(status_code=403, detail="This account is disabled. Contact the owner to reactivate it.")
    return u

def require_owner(user=Depends(get_current_user)):
    if user["role"] != "owner": raise HTTPException(status_code=403, detail="Owner access required.")
    return user
