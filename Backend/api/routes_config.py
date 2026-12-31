# Predator System - API Config Routes
# Version 1.0.0

from fastapi import APIRouter, Response, Query
from datetime import datetime
from typing import List, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

router = APIRouter()

@router.get("/")
async def list_config(device_id: str,
                      config_type: Optional[str] = Query(None)):
    """
    List configuration for a device
    
    Args:
        device_id: Device ID
        config_type: Configuration type (heartbeat, log, geo, etc.)
        
    Returns:
        Configuration list
    """
    db = sessionmanager.get_db()
    
    query = db.query(models.DeviceConfig)
    
    if config_type:
        query = query.filter(models.DeviceConfig.device_id == device_id)
    
    configs = query.all()
    db.close()
    
    return [
        {
            "config_id": c.config_id,
            "device_id": c.device_id,
            "config_type": c.config_type.value,
            "key": c.key,
            "value": c.value,
            "timestamp": c.timestamp.isoformat()
        }
        for c in configs
    ]

@router.get("/{device_id}/config")
async def get_device_config(device_id: str,
                            config_type: Optional[str] = Query(None)):
    """
    Get configuration for a specific device
    
    Args:
        device_id: Device ID
        config_type: Configuration type (heartbeat, log, geo, etc.)
        
    Returns:
        Configuration details
    """
    db = sessionmanager.get_db()
    
    query = db.query(models.DeviceConfig).filter(models.DeviceConfig.device_id == device_id)
    
    if config_type:
        query = query.filter(models.DeviceConfig.config_type.name == config_type)
    
    config = query.first()
    db.close()
    
    if not config:
        return {"status": "not_found", "error": "Config not found"}
    
    return {
        "config_id": config.config_id,
        "device_id": config.device_id,
        "config_type": config.config_type.value,
        "key": config.key,
        "value": config.value,
        "timestamp": config.timestamp.isoformat()
    }

@router.get("/{device_id}/config/{config_type}")
async def get_config_type(device_id: str, config_type: str):
    """
    Get configuration of a specific type
    
    Args:
        device_id: Device ID
        config_type: Configuration type (heartbeat, log, geo, etc.)
        
    Returns:
        Configuration details
    """
    return await get_device_config(device_id, config_type)
