"""
GreenFleetSim – FastAPI Application
=====================================
Main application entry point with CORS, static files, and logging.

Run with: python -m api.app
"""

import logging
import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
# Ensure project root is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.settings import API_HOST, API_PORT, CORS_ORIGINS
from api.routes import router

# ═══════════════════════════════════════════════════════════════
# LOGGING
# ═══════════════════════════════════════════════════════════════
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-25s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("GreenFleetSim")


# ═══════════════════════════════════════════════════════════════
# APPLICATION
# ═══════════════════════════════════════════════════════════════
app = FastAPI(
    title="GreenFleetSim",
    description=(
        "🌿 Sustainable Fleet Optimization Platform for India\n\n"
        "AI-powered logistics engine using Hybrid ACO + Local Search\n"
        "for Multi-City Vehicle Routing with sustainability scoring."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(router, prefix="/api")

# Static files (frontend)
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def serve_frontend():
    """Serve the frontend application."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {
        "service": "GreenFleetSim",
        "status": "running",
        "docs": "/docs",
        "frontend": "not found – place index.html in frontend/",
    }


@app.on_event("startup")
async def startup_event():
    """Application startup tasks."""
    logger.info("=" * 60)
    logger.info("🌿 GreenFleetSim – Starting up...")
    logger.info("=" * 60)

    # Pre-train ML model if needed
    try:
        from ml_model.predictor import VehiclePredictor
        predictor = VehiclePredictor()
        logger.info("✅ ML Model ready")
    except Exception as e:
        logger.warning(f"⚠️ ML Model init warning: {e}")

    logger.info(f"📡 API ready at http://localhost:{API_PORT}")
    logger.info(f"📖 Docs at http://localhost:{API_PORT}/docs")
    logger.info(f"🌐 Frontend at http://localhost:{API_PORT}/")


# ═══════════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.app:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        log_level="info",
    )
