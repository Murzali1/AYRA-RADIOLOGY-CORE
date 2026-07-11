"""
AYRA FastAPI Server

Main entry point for the API.
Integrates graph engine (Alpha) with classic cognitive core.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from src.config import APIConfig, Features
from src.api import graph_engine
from src.api import cfr_integration

# ===== Logging Setup =====
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ===== FastAPI Application =====
app = FastAPI(
    title="AYRA Diagnostic System API",
    description="Radiological diagnostic reasoning with graph-based analysis (Alpha)",
    version="1.0.0-alpha",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ===== CORS Middleware =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== Routes =====


@app.get("/")
async def root():
    """Root endpoint - API information."""
    return {
        "name": "AYRA Diagnostic System",
        "version": "1.0.0-alpha",
        "status": "ready",
        "features": {
            "graph_engine": Features.GRAPH_ENGINE_ENABLED,
            "graph_alpha_mode": Features.GRAPH_ALPHA_MODE,
            "flight_recorder": Features.FLIGHT_RECORDER_ENABLED,
        },
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "ayra-api",
        "graph_engine": "ready",
    }


# ===== CORS preflight handler =====
@app.options("/{full_path:path}")
async def preflight(full_path: str):
    """Handle CORS preflight requests."""
    return {}


# ===== Include Routers =====

if Features.GRAPH_ENGINE_ENABLED:
    app.include_router(graph_engine.router)
    logger.info("✓ Graph Engine (Alpha) registered at /api/graph/")

if Features.FLIGHT_RECORDER_ENABLED:
    app.include_router(cfr_integration.router)
    logger.info("✓ Cognitive Flight Recorder registered at /api/cfr/")

# Future: Include classic cognitive core routes here
# if Features.CLASSIC_CORE_ENABLED:
#     from src.api import cognitive_core
#     app.include_router(cognitive_core.router)
#     logger.info("✓ Classic Cognitive Core registered at /api/cognitive/")


# ===== Exception Handlers =====


@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle ValueError exceptions."""
    logger.error(f"ValueError: {exc}")
    return {
        "status": "error",
        "detail": str(exc),
    }


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle unexpected exceptions."""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return {
        "status": "error",
        "detail": "Internal server error",
    }


# ===== Startup/Shutdown Events =====


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("=" * 60)
    logger.info("AYRA Diagnostic System - Starting")
    logger.info("=" * 60)
    logger.info(f"API: {APIConfig.HOST}:{APIConfig.PORT}")
    logger.info(f"Graph Engine: {'Enabled (Alpha)' if Features.GRAPH_ENGINE_ENABLED else 'Disabled'}")
    logger.info(f"Flight Recorder: {'Enabled' if Features.FLIGHT_RECORDER_ENABLED else 'Disabled'}")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("AYRA Diagnostic System - Shutting down")


# ===== Main =====

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host=APIConfig.HOST,
        port=APIConfig.PORT,
        reload=APIConfig.RELOAD,
        log_level="info",
    )
