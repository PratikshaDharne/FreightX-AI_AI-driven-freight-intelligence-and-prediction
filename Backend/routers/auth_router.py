import re
from fastapi import APIRouter, Depends, HTTPException
from Backend import config
from Backend.database import db, now, iso
from Backend.schemas import RegisterIn, LoginIn, ProfileIn, PasswordIn, UsageIn
from Backend.security import hash_password, verify_password, create_token, password_issues
from Backend.dependencies import get_current_user
from Backend.services import audit_service

router = APIRouter()
EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")

def public(u): return {"id": u["id"], "full_name": u["full_name"], "email": u["email"], "role": u["role"], "status": u["status"], "created_at": iso(u["created_at"]), "last_login": iso(u["last_login"])}

@router.post("/auth/register")
def register(body: RegisterIn):
    name, email = body.full_name.strip(), body.email.strip().lower()
    if len(name) < 2: raise HTTPException(status_code=422, detail="Enter your full name.")
    if not EMAIL.match(email): raise HTTPException(status_code=422, detail="Enter a valid email address.")
    bad = password_issues(body.password)
    if bad: raise HTTPException(status_code=422, detail="Password needs " + ", ".join(bad) + ".")
    if email == config.OWNER_EMAIL or db.one("SELECT id FROM users WHERE email=%s", (email,)): raise HTTPException(status_code=409, detail="An account with this email already exists.")
    uid = db.execute("INSERT INTO users (full_name,email,password_hash,role,status,created_at,last_login) VALUES (%s,%s,%s,'user','active',%s,%s)", (name, email, hash_password(body.password), now(), now()))
    audit_service.log("auth_register", "info", email, "New account created")
    return {"access_token": create_token(uid, "user"), "user": public(db.one("SELECT * FROM users WHERE id=%s", (uid,)))}

@router.post("/auth/login")
def login(body: LoginIn):
    email = body.email.strip().lower(); u = db.one("SELECT * FROM users WHERE email=%s", (email,))
    if not u or not verify_password(body.password, u["password_hash"]):
        audit_service.log("auth_failed", "warning", email, "Failed sign-in attempt"); raise HTTPException(status_code=401, detail="Incorrect email or password.")
    if u["status"] != "active": raise HTTPException(status_code=403, detail="This account is disabled. Contact the owner to reactivate it.")
    db.execute("UPDATE users SET last_login=%s WHERE id=%s", (now(), u["id"])); audit_service.log("auth_login", "info", email, "Signed in")
    return {"access_token": create_token(u["id"], u["role"]), "user": public(db.one("SELECT * FROM users WHERE id=%s", (u["id"],)))}

@router.get("/auth/me")
def me(user=Depends(get_current_user)): return public(user)

@router.patch("/auth/me")
def update_me(body: ProfileIn, user=Depends(get_current_user)):
    if user["role"] == "owner": raise HTTPException(status_code=403, detail="The owner account cannot be changed here.")
    if len(body.full_name.strip()) < 2: raise HTTPException(status_code=422, detail="Enter your full name.")
    db.execute("UPDATE users SET full_name=%s WHERE id=%s", (body.full_name.strip(), user["id"])); return public(db.one("SELECT * FROM users WHERE id=%s", (user["id"],)))

@router.post("/auth/change-password")
def change_password(body: PasswordIn, user=Depends(get_current_user)):
    if user["role"] == "owner": raise HTTPException(status_code=403, detail="Change the owner password in the server configuration.")
    if not verify_password(body.current_password, user["password_hash"]): raise HTTPException(status_code=400, detail="Current password is incorrect.")
    bad = password_issues(body.new_password)
    if bad: raise HTTPException(status_code=422, detail="Password needs " + ", ".join(bad) + ".")
    db.execute("UPDATE users SET password_hash=%s WHERE id=%s", (hash_password(body.new_password), user["id"])); audit_service.log("password_change", "info", user["email"], "Password changed"); return {"ok": True}

@router.post("/usage")
def usage(body: UsageIn, user=Depends(get_current_user)):
    audit_service.log("feature_use", "info", user["email"], body.feature[:60]); return {"ok": True}
