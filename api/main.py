"""API entry point - FastAPI app with /api/v1 routes."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.endpoints import bulk_check_router, check_extension_router, workspace_scan_router, reports_router
from src.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    logger.info("Malicious Extension Identifier API starting")
    yield
    logger.info("API shutting down")


app = FastAPI(
    title="Malicious Chrome Extension Identifier API",
    description="Identify, track, and verify malicious Chrome extensions. Check Chrome Web Store existence and workspace presence.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Optional: add auth middleware
# app.middleware("http")(optional_auth_middleware)

# Mount routers under /api/v1
app.include_router(check_extension_router, prefix="/api/v1")
app.include_router(bulk_check_router, prefix="/api/v1")
app.include_router(workspace_scan_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")


@app.get("/health")
async def health():
    """Health check for load balancers."""
    return {"status": "ok", "service": "malicious-extension-identifier"}


@app.get("/")
async def root():
    """Root redirect to docs."""
    return {
        "service": "Malicious Chrome Extension Identifier API",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "endpoints": {
            "check_chrome_store": "POST /api/v1/check-chrome-store",
            "check_workspace": "POST /api/v1/check-workspace",
            "check_extension": "POST /api/v1/check-extension",
            "reports": "GET /api/v1/reports/scans",
        },
    }
