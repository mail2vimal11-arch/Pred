# Predator System - API Health Routes
# Version 1.0.0

from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse, PlainTextResponse
import time

router = APIRouter(prefix="/health")

@router.get("/live")
async def health_live():
    """
    Check if server is running
    
    Returns:
        JSON response with server status
    """
    return JSONResponse(content={
        "status": "live",
        "timestamp": time.time(),
        "version": "1.0.0"
    })

@router.get("/ready")
async def health_ready():
    """
    Check if server is ready to accept connections
    
    Returns:
        JSON response with server readiness
    """
    return JSONResponse(content={
        "status": "ready",
        "timestamp": time.time(),
        "version": "1.0.0"
    })

@router.get("/version")
async def health_version():
    """
    Get server version
    
    Returns:
        JSON response with version info
    """
    return JSONResponse(content={
        "status": "ok",
        "version": "1.0.0",
        "title": "Predator C2 Server",
        "api_version": "v1"
    })
