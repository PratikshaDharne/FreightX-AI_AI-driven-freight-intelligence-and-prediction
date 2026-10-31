"""FreightX AI backend.   Run from the project root:   python -m uvicorn Backend.main:app --reload --port 8010
Serves the API and (for convenience) the Frontend folder at http://127.0.0.1:8000/"""
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from Backend import config
from Backend.database import db
from Backend.seed_owner import ensure_owner
from Backend.routers import auth_router, prediction_router, rl_router, chat_router, news_router, owner_router, ds_router
from Backend.services import model_loader, rl_service, audit_service, news_service
from Backend.services.data_store import store

@asynccontextmanager
async def lifespan(app):
    ensure_owner(); rl_service.ensure_initial(); store()
    st = model_loader.load(force=True)
    audit_service.log("model_load", "info" if st["status"] == "loaded" else "error", "system", "Model loaded: %s" % (st["card"]["version"] if st["card"] else st["error"]))
    threading.Thread(target=lambda: news_service.get(limit=1), daemon=True).start()
    yield

app = FastAPI(title="FreightX AI v2", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.exception_handler(Exception)
async def on_error(request: Request, exc: Exception):
    audit_service.log("api_error", "error", None, "%s %s: %s" % (request.method, request.url.path, str(exc)[:200]))
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on the server."})

@app.get("/health")
def health(): return {"status": "ok", "database": db.ping(), "model": model_loader.status()["status"]}

for r in (auth_router.router, prediction_router.router, rl_router.router, chat_router.router, news_router.router, owner_router.router, ds_router.router): app.include_router(r)
app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
