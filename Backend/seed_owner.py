"""Creates the single owner account (idempotent). Credentials come from .env (OWNER_EMAIL / OWNER_PASSWORD / OWNER_NAME).
Run:  python -m Backend.seed_owner"""
from Backend import config
from Backend.database import db, now
from Backend.security import hash_password

def ensure_owner():
    db.init_schema()
    u = db.one("SELECT id FROM users WHERE email=%s", (config.OWNER_EMAIL,))
    if u: return "exists"
    db.execute("INSERT INTO users (full_name,email,password_hash,role,status,created_at,last_login) VALUES (%s,%s,%s,'owner','active',%s,NULL)", (config.OWNER_NAME, config.OWNER_EMAIL, hash_password(config.OWNER_PASSWORD), now()))
    return "created"

if __name__ == "__main__":
    print("Owner account:", ensure_owner(), "(" + config.OWNER_EMAIL + ")")
