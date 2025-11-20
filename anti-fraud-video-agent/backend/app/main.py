"""
Anti-Fraud Video Agent System - Main Application
FastAPI backend with LangGraph orchestration for 5 parallel security agents
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import structlog
from prometheus_client import make_asgi_app

from app.core.config import settings
from app.core.logging import setup_logging
from app.api import transactions, verification, admin, health
from app.services.websocket_manager import ConnectionManager

# Setup structured logging
setup_logging()
logger = structlog.get_logger()

# WebSocket connection manager
ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("starting_application", version=settings.VERSION)
    
    # Initialize services
    # await init_database()
    # await init_redis()
    # await init_vault()
    
    logger.info("application_started")
    yield
    
    # Cleanup
    logger.info("shutting_down_application")
    # await cleanup_connections()


# Create FastAPI application
app = FastAPI(
    title="Anti-Fraud Video Agent API",
    description="Production-ready fraud prevention system for Indian banks",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["Transactions"])
app.include_router(verification.router, prefix="/api/v1/verification", tags=["Verification"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Anti-Fraud Video Agent API",
        "version": settings.VERSION,
        "status": "operational",
        "docs": "/docs",
    }


@app.websocket("/ws/verification/{session_id}")
async def websocket_verification_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time verification updates
    Used by mobile SDK to receive live updates during verification
    """
    await ws_manager.connect(websocket, session_id)
    
    try:
        while True:
            # Receive messages from client (video frames, audio chunks)
            data = await websocket.receive_json()
            
            # Process based on message type
            if data.get("type") == "video_frame":
                # Forward to liveness/face match agents
                await ws_manager.broadcast_to_session(
                    session_id,
                    {"type": "processing", "agent": "liveness"}
                )
            elif data.get("type") == "audio_chunk":
                # Forward to voice biometrics/STT
                await ws_manager.broadcast_to_session(
                    session_id,
                    {"type": "processing", "agent": "voice"}
                )
            elif data.get("type") == "answer":
                # Process answer to secret question or intent
                await ws_manager.broadcast_to_session(
                    session_id,
                    {"type": "processing", "agent": "verification"}
                )
                
    except WebSocketDisconnect:
        ws_manager.disconnect(session_id)
        logger.info("websocket_disconnected", session_id=session_id)
    except Exception as e:
        logger.error("websocket_error", session_id=session_id, error=str(e))
        ws_manager.disconnect(session_id)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(
        "unhandled_exception",
        path=request.url.path,
        method=request.method,
        error=str(exc),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
        },
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
