from fastapi import APIRouter, Depends, HTTPException
from Backend.database import db, now, iso, j, unj
from Backend.dependencies import get_current_user
from Backend.schemas import ChatIn
from Backend.services import rag_service, audit_service

router = APIRouter()

@router.post("/chat")
def chat(body: ChatIn, user=Depends(get_current_user)):
    msg = body.message.strip()
    if not msg: raise HTTPException(status_code=422, detail="Type a question first.")
    if len(msg) > 800: raise HTTPException(status_code=422, detail="Please keep the question under 800 characters.")
    db.execute("INSERT INTO chat_messages (user_id,created_at,role,content) VALUES (%s,%s,'user',%s)", (user["id"], now(), msg))
    res = rag_service.answer(user, msg, body.prediction_id)
    db.execute("INSERT INTO chat_messages (user_id,created_at,role,content,sources_json,grounded,llm_used) VALUES (%s,%s,'assistant',%s,%s,%s,%s)", (user["id"], now(), res["answer"], j(res["sources"]), 1 if res["grounded"] else 0, 1 if res["llm_used"] else 0))
    return res

@router.get("/chat/history")
def history(user=Depends(get_current_user)):
    rows = db.query("SELECT * FROM chat_messages WHERE user_id=%s ORDER BY id DESC LIMIT 60", (user["id"],))
    return [{"role": r["role"], "content": r["content"], "time": iso(r["created_at"]), "sources": unj(r["sources_json"], []), "grounded": bool(r["grounded"]) if r["grounded"] is not None else None, "llm_used": bool(r["llm_used"]) if r["llm_used"] is not None else None} for r in reversed(rows)]

@router.delete("/chat/history")
def clear(user=Depends(get_current_user)):
    db.execute("DELETE FROM chat_messages WHERE user_id=%s", (user["id"],)); return {"ok": True}
