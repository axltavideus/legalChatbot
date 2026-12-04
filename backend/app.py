"""Hugging Face Spaces entry point for LexIndo Backend API.
Uses Gradio Native Launcher (app.launch / demo.launch) to avoid Uvicorn port collisions.
"""
import os
import sys

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import spaces
import gradio as gr
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi import Depends

from app.config import settings
from app.database import engine, Base, SessionLocal, get_db
from app.routers import auth, chat, corpus, saved, feedback, plans, admin_dashboard

# 1. Inisialisasi Database & Auto-Seed jika korpus kosong
Base.metadata.create_all(bind=engine)
try:
    from app.models.regulation import Regulation
    from seed.seed import run_seed
    db = SessionLocal()
    reg_count = db.query(Regulation).count()
    if reg_count == 0:
        print("[Startup] Corpus is empty. Running auto-seed...", flush=True)
        run_seed()
        print("[Startup] Auto-seed finished successfully.", flush=True)
    else:
        print(f"[Startup] Corpus contains {reg_count} regulations. Ready.", flush=True)
    db.close()
except Exception as e:
    print(f"[Startup] Notice: {e}", flush=True)


# 2. Fungsi inferensi terikat ZeroGPU
@spaces.GPU
def ping_service(message: str = "ping"):
    """Fungsi inference dummy untuk memvalidasi alokasi GPU di Hugging Face."""
    return f"LexIndo Backend Aktif: {message}"


# 3. Setup Server menggunakan Gradio Server atau Blocks dengan FastAPI Routers
try:
    from gradio import Server
    app = Server()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
    app.include_router(corpus.router, prefix="/api/corpus", tags=["corpus"])
    app.include_router(saved.router, prefix="/api/saved", tags=["saved"])
    app.include_router(feedback.router, prefix="/api/feedback", tags=["feedback"])
    app.include_router(plans.router, prefix="/api/plans", tags=["plans"])
    app.include_router(admin_dashboard.router, prefix="/api/admin/dashboard", tags=["admin-dashboard"])

    @app.get("/health")
    @app.get("/api/health")
    def health_check(db: Session = Depends(get_db)):
        db_status = "connected"
        try:
            db.execute(text("SELECT 1"))
        except Exception as e:
            db_status = f"unhealthy: {e}"

        chroma_status = "ready"
        try:
            from app.services.vector_store import get_chroma_client
            client = get_chroma_client()
            client.heartbeat()
        except Exception as e:
            chroma_status = f"unhealthy: {e}"

        is_healthy = db_status == "connected" and "unhealthy" not in chroma_status
        return {
            "status": "ok" if is_healthy else "degraded",
            "app": "LexIndo",
            "version": "1.0.0",
            "database": db_status,
            "chromadb": chroma_status,
            "embedding_provider": settings.EMBEDDING_PROVIDER,
            "mock_llm": settings.MOCK_LLM,
        }

    @app.api(name="ping")
    def api_ping(msg: str = "ping") -> str:
        return ping_service(msg)

    if __name__ == "__main__":
        # Gunakan native launcher bawaan Gradio (tanpa uvicorn.run manual)
        app.launch()

except Exception:
    # Fallback ke interface Blocks standar jika Server class berbeda
    demo = gr.Interface(
        fn=ping_service,
        inputs=gr.Textbox(label="Status Probe", value="LexIndo System Ready"),
        outputs=gr.Textbox(label="Hasil"),
        title="⚖️ LexIndo Backend API Server",
        description="Backend API FastAPI aktif melayani REST API di `/api/*`, Swagger UI di `/docs`, dan Health check di `/health`."
    )
    demo.app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    demo.app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    demo.app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
    demo.app.include_router(corpus.router, prefix="/api/corpus", tags=["corpus"])
    demo.app.include_router(saved.router, prefix="/api/saved", tags=["saved"])
    demo.app.include_router(feedback.router, prefix="/api/feedback", tags=["feedback"])
    demo.app.include_router(plans.router, prefix="/api/plans", tags=["plans"])
    demo.app.include_router(admin_dashboard.router, prefix="/api/admin/dashboard", tags=["admin-dashboard"])

    @demo.app.get("/health")
    @demo.app.get("/api/health")
    def health_check_demo(db: Session = Depends(get_db)):
        return {"status": "ok", "app": "LexIndo", "version": "1.0.0"}

    if __name__ == "__main__":
        demo.launch()
