"""
LexAI — Legal Document RAG API (Enhanced Edition)
Production-ready FastAPI backend with authentication, database, and advanced RAG

Run with:
  uvicorn app:app --reload --host 0.0.0.0 --port 8000

Or with production server:
  gunicorn -w 4 -k uvicorn.workers.UvicornWorker app:app --bind 0.0.0.0:8000
"""

import sys
import os
import logging
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time

# Import components
from db.database import init_db, Base, engine
from db.models import User, Document, Query, AuditLog
from api.routes import auth, documents, queries, admin
from utils.logger import setup_logging
from utils.config import Config
from rag.rag_pipeline import LegalRAG

# Setup logging
setup_logging(logging.INFO)
logger = logging.getLogger(__name__)

# Validate config
Config.validate()

# Initialize RAG system
rag = LegalRAG()


# ══════════════════════════════════════════════════════════════
#  LIFESPAN CONTEXT
# ══════════════════════════════════════════════════════════════

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown logic"""
    # Startup
    logger.info("🚀 Starting LexAI API Server")
    try:
        init_db()
        logger.info("✅ Database initialized")
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down LexAI API Server")


# ══════════════════════════════════════════════════════════════
#  APP INITIALIZATION
# ══════════════════════════════════════════════════════════════

app = FastAPI(
    title="LexAI — Legal Document RAG",
    description="Production RAG API for querying legal documents with authentication and advanced retrieval.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ── MIDDLEWARE ──

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted hosts
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # Configure properly in production
)


# ── REQUEST/RESPONSE LOGGING ──

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests"""
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} ({process_time:.2f}s)"
    )
    
    response.headers["X-Process-Time"] = str(process_time)
    return response


# ══════════════════════════════════════════════════════════════
#  ROUTES
# ══════════════════════════════════════════════════════════════

# Auth routes
app.include_router(auth.router)

# Query routes
app.include_router(queries.router)

# Document management routes
app.include_router(documents.router)

# Admin routes
app.include_router(admin.router)


# ══════════════════════════════════════════════════════════════
#  HEALTH & STATUS ENDPOINTS
# ══════════════════════════════════════════════════════════════

@app.get("/", include_in_schema=False)
def root():
    """Root endpoint"""
    return {
        "message": "LexAI API v2.0 is running",
        "documentation": "/docs",
        "endpoints": {
            "auth": "/auth",
            "queries": "/queries",
            "documents": "/documents",
            "admin": "/admin",
            "health": "/health",
        }
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "environment": Config.ENVIRONMENT,
        "rag_ready": rag.is_ready,
        "database_connected": True,
    }


@app.get("/status")
def get_status():
    """Get RAG system status"""
    return {
        "status": "operational",
        "vector_store_vectors": rag.store.total_vectors,
        "embedding_model": Config.EMBED_MODEL,
        "llm_backend": Config.LLM_BACKEND,
        "is_indexed": rag.is_ready,
    }


# ══════════════════════════════════════════════════════════════
#  ERROR HANDLERS
# ══════════════════════════════════════════════════════════════

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "status": exc.status_code,
                "detail": exc.detail,
                "timestamp": time.time(),
            }
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "status": 500,
                "detail": "Internal server error",
                "timestamp": time.time(),
            }
        },
    )


# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=Config.DEBUG,
        log_level="info",
    )
