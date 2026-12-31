# Predator System - API Devices Routes
# Version 1.0.0

from fastapi import APIRouter, Response, Query
from datetime import datetime
from typing import List, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

router = APIRouter()

@router.get("/")
async def list_devices(device_type: Optional[str] = Query(None), 
                        status: Optional[str] = Query(None),
                        limit: int = Query(100),
                        offset: int = Query(0)):
    """
    List all active devices
    
    Args:
        device_type: Filter by device type (android, ios, etc.)
        status: Filter by device status (active, idle, sleep, eject)
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        List of devices
    """
    db = sessionmanager.get_db()
    
    query = db.query(models.Device)
    
    if device_type:
        query = query.filter(models.Device.platform == models.DeviceType(device_type))
    
    if status:
        query = query.filter(models.Device.status.name == status)
    
    devices = query.order_by(models.Device.last_seen.desc()).limit(limit).offset(offset).all()
    db.close()
    
    return [
        {
            "device_id": d.device_id,
            "alias": d.alias,
            "platform": d.platform.value,
            "version": d.version,
            "model": d.model,
            "os_version": d.os_version,
            "battery": d.battery,
            "last_seen": d.last_seen.isoformat(),
            "status": d.status.value,
            "config": d.config,
            "group": d.group,
            "user": d.user,
            "ip": d.ip,
            "location": d.location
        }
        for d in devices
    ]

@router.get("/{device_id}")
async def get_device(device_id: str):
    """
    Get device by ID
    
    Args:
        device_id: Device ID
        
    Returns:
        Device details or 404
    """
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        return {"status": "not_found", "error": "Device not found"}
    
    return {
        "device_id": device.device_id,
        "alias": device.alias,
        "platform": device.platform.value,
        "version": device.version,
        "model": device.model,
        "os_version": device.os_version,
        "battery": device.battery,
        "last_seen": device.last_seen.isoformat(),
        "status": device.status.value,
        "config": device.config,
        "group": device.group,
        "user": device.user,
        "ip": device.ip,
        "location": device.location
    }

@router.post("/{device_id}/wake")
async def wake_device(device_id: str):
    """
    Wake a device (transition from sleep to active)
    
    Args:
        device_id: Device ID
        
    Returns:
        Status response
    """
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        return {"status": "not_found", "error": "Device not found"}
    
    device.status = models.DeviceStatus.ACTIVE
    device.last_seen = datetime.utcnow()
    device.config = json.dumps({"action": "wake", "timestamp": device.last_seen.isoformat()})
    
    db.commit()
    
    return {
        "status": "ok",
        "module": "wake",
        "device_id": device_id,
        "status": device.status.value,
        "last_seen": device.last_seen.isoformat()
    }

@router.post("/{device_id}/sleep")
async def sleep_device(device_id: str):
    """
    Put device to sleep
    
    Args:
        device_id: Device ID
        
    Returns:
        Status response
    """
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        return {"status": "not_found", "error": "Device not found"}
    
    device.status = models.DeviceStatus.SLEEP
    device.last_seen = datetime.utcnow()
    device.config = json.dumps({"action": "sleep", "timestamp": device.last_seen.isoformat()})
    
    db.commit()
    
    return {
        "status": "ok",
        "module": "sleep",
        "device_id": device_id,
        "status": device.status.value,
        "last_seen": device.last_seen.isoformat()
    }

@router.post("/{device_id}/eject")
async def eject_device(device_id: str):
    """
    Eject device (remote wipe/sleep)
    
    Args:
        device_id: Device ID
        
    Returns:
        Status response
    """
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        return {"status": "not_found", "error": "Device not found"}
    
    device.status = models.DeviceStatus.EJECT
    device.last_seen = datetime.utcnow()
    device.config = json.dumps({"action": "eject", "timestamp": device.last_seen.isoformat()})
    
    db.commit()
    
    return {
        "status": "ok",
        "module": "eject",
        "device_id": device_id,
        "status": device.status.value,
        "last_seen": device.last_seen.isoformat()
    }

@router.post("/{device_id}/config")
async def configure_device(device_id: str, 
                           config_type: str = "push",
                           key: Optional[str] = None,
                           value: Optional[str] = None):
    """
    Configure device
    
    Args:
        device_id: Device ID
        config_type: Configuration type (push, pull, module)
        key: Configuration key (optional)
        value: Configuration value (optional)
        
    Returns:
        Status response
    """
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        return {"status": "not_found", "error": "Device not found"}
    
    if config_type == "push":
        if not key or not value:
            return {"status": "ok", "module": "config", "type": config_type, "key": key, "value": value}
        
        device.config = json.dumps({
            "action": config_type,
            "key": key,
            "value": value,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        db.commit()
        return {
            "status": "ok",
            "module": "config",
            "type": config_type,
            "key": key,
            "value": value
        }
    
    elif config_type == "pull":
        return {
            "status": "ok",
            "module": "config",
            "type": config_type,
            "config": device.config or {}
        }
    
    return {
        "status": "ok",
        "module": "config",
        "type": config_type,
        "key": key,
        "value": value
    }
