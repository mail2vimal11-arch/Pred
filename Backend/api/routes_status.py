# Predator System - API Status Routes
# Version 1.0.0

from fastapi import APIRouter, Response
from datetime import datetime
from typing import List, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

router = APIRouter()

@router.get("/")
async def list_status(device_id: str,
                      limit: int = Query(100),
                      offset: int = Query(0)):
    """
    List status for a device
    
    Args:
        device_id: Device ID
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        Status list
    """
    db = sessionmanager.get_db()
    
    query = db.query(models.DeviceStatus).filter(models.DeviceStatus.device_id == device_id)
    
    statuses = query.order_by(models.DeviceStatus.timestamp.desc()).limit(limit).offset(offset).all()
    db.close()
    
    return [
        {
            "status_id": s.status_id,
            "device_id": s.device_id,
            "status": s.status.value,
            "timestamp": s.timestamp.isoformat()
        }
        for s in statuses
    ]

@router.get("/{device_id}/status")
async def get_device_status(device_id: str,
                            limit: int = Query(100),
                            offset: int = Query(0)):
    """
    Get status for a specific device
    
    Args:
        device_id: Device ID
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        Status details
    """
    return await list_status(device_id, limit, offset)
