import threading
from typing import Optional
from fastapi import APIRouter, Depends
from Backend.dependencies import get_current_user
from Backend.services import news_service

router = APIRouter()

@router.get("/news")
def news(source: Optional[str] = None, q: Optional[str] = None, category: Optional[str] = None, user=Depends(get_current_user)):
    return news_service.get(source, q, 80, category)

@router.post("/news/refresh")
def refresh(user=Depends(get_current_user)):
    threading.Thread(target=news_service.refresh, daemon=True).start(); return {"started": True}
