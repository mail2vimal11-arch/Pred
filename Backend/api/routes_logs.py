# Predator System - API Logs Routes
# Version 1.0.0

from fastapi import APIRouter, Response
from datetime import datetime, timedelta
from typing import List, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

router = APIRouter()

@router.get("/")
async def list_logs(device_id: str, 
                    log_type: str = None,
                    start: Optional[str] = None,
                    end: Optional[str] = None,
                    limit: int = Query(100),
                    offset: int = Query(0)):
    """
    List logs for a device
    
    Args:
        device_id: Device ID
        log_type: Filter by log type (geo, keys, audio, etc.)
        start: Start timestamp (ISO format)
        end: End timestamp (ISO format)
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        List of logs
    """
    db = sessionmanager.get_db()
    
    query = db.query(models.DeviceLog).filter(models.DeviceLog.device_id == device_id)
    
    if log_type:
        query = query.filter(models.DeviceLog.log_type.name == log_type)
    
    if start:
        query = query.filter(models.DeviceLog.timestamp >= datetime.fromisoformat(start.replace("Z", "+00:00")))
    
    if end:
        query = query.filter(models.DeviceLog.timestamp <= datetime.fromisoformat(end.replace("Z", "+00:00")))
    
    logs = query.order_by(models.DeviceLog.timestamp.desc()).limit(limit).offset(offset).all()
    db.close()
    
    return [
        {
            "log_id": l.log_id,
            "device_id": l.device_id,
            "log_type": l.log_type.value,
            "timestamp": l.timestamp.isoformat(),
            "payload": l.payload,
            "config": l.config,
            "size": l.size
        }
        for l in logs
    ]

@router.get("/{device_id}/logs")
async def get_device_logs(device_id: str,
                          log_type: str = None,
                          start: Optional[str] = None,
                          end: Optional[str] = None,
                          limit: int = Query(100),
                          offset: int = Query(0)):
    """
    Get logs for a specific device
    
    Args:
        device_id: Device ID
        log_type: Filter by log type (geo, keys, audio, etc.)
        start: Start timestamp (ISO format)
        end: End timestamp (ISO format)
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        List of logs
    """
    return await list_logs(device_id, log_type, start, end, limit, offset)

@router.get("/{device_id}/logs/{log_type}")
async def get_log_type(device_id: str, log_type: str,
                       start: Optional[str] = None,
                       end: Optional[str] = None,
                       limit: int = Query(100),
                       offset: int = Query(0)):
    """
    Get logs of a specific type for a device
    
    Args:
        device_id: Device ID
        log_type: Log type (geo, keys, audio, etc.)
        start: Start timestamp (ISO format)
        end: End timestamp (ISO format)
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        List of logs
    """
    return await list_logs(device_id, log_type, start, end, limit, offset)

@router.get("/{device_id}/logs/{log_type}/{start}/{end}")
async def get_log_range(device_id: str, log_type: str,
                        start: str, end: str,
                        limit: int = Query(100),
                        offset: int = Query(0)):
    """
    Get logs within a time range
    
    Args:
        device_id: Device ID
        log_type: Log type (geo, keys, audio, etc.)
        start: Start timestamp (ISO format)
        end: End timestamp (ISO format)
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        List of logs
    """
    return await list_logs(device_id, log_type, start, end, limit, offset)
