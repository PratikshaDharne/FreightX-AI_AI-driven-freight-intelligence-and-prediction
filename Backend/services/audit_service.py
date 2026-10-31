from Backend.database import db, now

def log(type_, level, email, message):
    try:
        db.execute("INSERT INTO audit_logs (created_at, type, level, user_email, message) VALUES (%s,%s,%s,%s,%s)", (now(), type_, level, email, str(message)[:500]))
    except Exception:
        pass
