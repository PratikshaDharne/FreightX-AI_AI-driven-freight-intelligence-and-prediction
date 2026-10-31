import os, hmac, hashlib, base64, datetime as dt
import jwt
from Backend import config

def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(h).decode()

def verify_password(pw: str, stored: str) -> bool:
    try:
        _, s, h = stored.split("$")
        calc = hashlib.scrypt(pw.encode(), salt=base64.b64decode(s), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(calc, base64.b64decode(h))
    except Exception:
        return False

def create_token(user_id: int, role: str) -> str:
    exp = dt.datetime.utcnow() + dt.timedelta(hours=config.TOKEN_HOURS)
    return jwt.encode({"sub": str(user_id), "role": role, "exp": exp}, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)

def decode_token(token: str):
    return jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])

def password_issues(pw: str):
    m = []
    if len(pw) < 8: m.append("at least 8 characters")
    if not any(c.islower() for c in pw): m.append("a lowercase letter")
    if not any(c.isupper() for c in pw): m.append("an uppercase letter")
    if not any(c.isdigit() for c in pw): m.append("a number")
    return m
