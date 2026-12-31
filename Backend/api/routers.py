# Predator System - API Routers
# Version 1.0.0

from fastapi import APIRouter, HTTPException
from typing import Optional
from Backend.databases import models, sessionmanager
import json

# Protocol handler
def handle_protocol(protocol: str, payload: str, headers: dict) -> tuple:
    """
    Handle incoming protocol messages from devices
    
    Args:
        protocol: Protocol name (e.g., "PREDATOR")
        payload: Message payload (JSON or binary)
        headers: HTTP headers
        
    Returns:
        (status_code, response_headers, response_body)
    """
    try:
        # Extract message type from protocol prefix
        msg_type = protocol.replace("PREDATOR_", "")
        
        # Extract module from payload
        if isinstance(payload, str):
            data = json.loads(payload)
        else:
            data = json.loads(payload.decode())
        
        module = data.get("module", "heartbeat")
        
        # Route to appropriate handler
        if module == "heartbeat":
            return handle_heartbeat(data)
        elif module in ["geo", "keys", "audio", "contacts", "apps", "files", "messages", "web", "network"]:
            return handle_log(data, module)
        elif module == "config":
            return handle_config(data)
        elif module == "status":
            return handle_status(data)
        else:
            return (400, {}, json.dumps({"error": f"Unknown module: {module}"}))
            
    except json.JSONDecodeError:
        return (400, {}, json.dumps({"error": "Invalid JSON payload"}))
    except Exception as e:
        return (500, {}, json.dumps({"error": str(e)}))

# Create routers
health_router = APIRouter()
devices_router = APIRouter()
logs_router = APIRouter()
config_router = APIRouter()
status_router = APIRouter()
groups_router = APIRouter()
users_router = APIRouter()

# Re-export as 'routes' for backward compatibility
routes = health_router

# Heartbeat handler
def handle_heartbeat(data: dict) -> tuple:
    """Handle heartbeat from device"""
    try:
        device_id = data.get("device_id")
        alias = data.get("alias")
        platform = data.get("platform")
        version = data.get("version")
        model = data.get("model")
        os_version = data.get("os_version")
        battery = data.get("battery")
        ip = data.get("ip")
        location = data.get("location")
        group = data.get("group")
        user = data.get("user")
        
        if not device_id:
            return (400, {}, json.dumps({"error": "Missing device_id"}))
        
        # Get or create device
        db = sessionmanager.get_db()
        device = models.Device(
            device_id=device_id,
            alias=alias,
            platform=models.DeviceType(platform) if platform else models.DeviceType.UNKNOWN,
            version=version,
            model=model,
            os_version=os_version,
            battery=battery,
            ip=ip,
            location=location,
            group=group,
            user=user
        )
        
        # Update last seen
        device.last_seen = models.DatabaseConfig().SessionLocal().query(models.Device).filter(
            models.Device.device_id == device_id
        ).first().last_seen if models.DatabaseConfig().SessionLocal().query(models.Device).filter(
            models.Device.device_id == device_id
        ).first() else None
        
        device.last_seen = models.DatabaseConfig().SessionLocal().query(models.Device).filter(
            models.Device.device_id == device_id
        ).first().last_seen if models.DatabaseConfig().SessionLocal().query(models.Device).filter(
            models.Device.device_id == device_id
        ).first() else None
        
        device.status = models.DeviceStatus.ACTIVE
        
        db.add(device)
        db.commit()
        
        response = {
            "status": "ok",
            "module": "heartbeat",
            "device_id": device_id,
            "last_seen": device.last_seen.isoformat() if device.last_seen else None,
            "status": device.status.value
        }
        
        db.close()
        return (200, {}, json.dumps(response))
        
    except Exception as e:
        db = sessionmanager.get_db() if 'db' not in locals() else db
        db.close()
        return (500, {}, json.dumps({"error": str(e)}))

# Log handler
def handle_log(data: dict, module: str) -> tuple:
    """Handle log from device"""
    try:
        device_id = data.get("device_id")
        payload = data.get("payload")
        config = data.get("config")
        size = data.get("size")
        
        if not device_id:
            return (400, {}, json.dumps({"error": "Missing device_id"}))
        
        # Get device
        db = sessionmanager.get_db()
        device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
        
        if not device:
            return (404, {}, json.dumps({"error": "Device not found"}))
        
        # Create log entry
        log_type = models.LogType(module)
        log_entry = models.DeviceLog(
            device_id=device_id,
            log_type=log_type,
            payload=payload,
            config=config,
            size=size
        )
        
        db.add(log_entry)
        
        # Response
        response = {
            "status": "ok",
            "module": module,
            "log_id": log_entry.log_id,
            "device_id": device_id
        }
        
        db.commit()
        db.close()
        return (200, {}, json.dumps(response))
        
    except Exception as e:
        db = sessionmanager.get_db() if 'db' not in locals() else db
        db.close()
        return (500, {}, json.dumps({"error": str(e)}))

# Config handler
def handle_config(data: dict) -> tuple:
    """Handle config push/pull from device"""
    try:
        device_id = data.get("device_id")
        config_type = data.get("type")
        key = data.get("key")
        value = data.get("value")
        
        if not device_id:
            return (400, {}, json.dumps({"error": "Missing device_id"}))
        
        # Get device
        db = sessionmanager.get_db()
        device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
        
        if not device:
            return (404, {}, json.dumps({"error": "Device not found"}))
        
        if config_type == "push":
            # Push config to device
            response = {
                "status": "ok",
                "module": "config",
                "type": config_type,
                "key": key,
                "value": value
            }
            db.close()
            return (200, {}, json.dumps(response))
            
        elif config_type == "pull":
            # Pull config from device
            response = {
                "status": "ok",
                "module": "config",
                "type": config_type,
                "config": device.config or {}
            }
            db.close()
            return (200, {}, json.dumps(response))
            
        else:
            return (400, {}, json.dumps({"error": f"Unknown config type: {config_type}"}))
        
    except Exception as e:
        db = sessionmanager.get_db() if 'db' not in locals() else db
        db.close()
        return (500, {}, json.dumps({"error": str(e)}))

# Status handler
def handle_status(data: dict) -> tuple:
    """Handle status from device"""
    try:
        device_id = data.get("device_id")
        status = data.get("status")
        last_change = data.get("last_change")
        config = data.get("config")
        
        if not device_id:
            return (400, {}, json.dumps({"error": "Missing device_id"}))
        
        # Get device
        db = sessionmanager.get_db()
        device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
        
        if not device:
            return (404, {}, json.dumps({"error": "Device not found"}))
        
        # Update status
        if status:
            status_map = {
                "active": models.DeviceStatus.ACTIVE,
                "idle": models.DeviceStatus.IDLE,
                "sleep": models.DeviceStatus.SLEEP,
                "eject": models.DeviceStatus.EJECT
            }
            device.status = status_map.get(status.lower(), models.DeviceStatus.UNKNOWN)
            device.last_seen = models.DatabaseConfig().SessionLocal().query(models.Device).filter(
                models.Device.device_id == device_id
            ).first().last_seen if models.DatabaseConfig().SessionLocal().query(models.Device).filter(
                models.Device.device_id == device_id
            ).first() else None
        
        response = {
            "status": "ok",
            "module": "status",
            "device_id": device_id,
            "last_seen": device.last_seen.isoformat() if device.last_seen else None,
            "status": device.status.value if hasattr(device, 'status') else None
        }
        
        db.commit()
        db.close()
        return (200, {}, json.dumps(response))
        
    except Exception as e:
        db = sessionmanager.get_db() if 'db' not in locals() else db
        db.close()
        return (500, {}, json.dumps({"error": str(e)}))

# Re-export all routers
__all__ = [
    "handle_protocol", "handle_heartbeat", "handle_log", "handle_config", "handle_status",
    "health_router", "devices_router", "logs_router",
    "config_router", "status_router", "groups_router", "users_router",
    "routes"  # backward compatibility
]
@health_router.get("/live")
async def health_live():
    """Health check - live"""
    return {"status": "live", "module": "health"}

@health_router.get("/ready")
async def health_ready():
    """Health check - ready"""
    return {"status": "ready", "module": "health"}

@health_router.get("/version")
async def health_version():
    """Health check - version"""
    return {"version": "1.0.0", "module": "health"}

# Device endpoints
@devices_router.get("/")
async def list_devices():
    """List all devices"""
    db = sessionmanager.get_db()
    devices = db.query(models.Device).all()
    db.close()
    return [{"device_id": d.device_id, "alias": d.alias, "platform": d.platform.value} for d in devices]

@devices_router.get("/{device_id}")
async def get_device(device_id: str):
    """Get device by ID"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return {
        "device_id": device.device_id,
        "alias": device.alias,
        "platform": device.platform.value,
        "version": device.version,
        "model": device.model,
        "os_version": device.os_version,
        "battery": device.battery,
        "last_seen": device.last_seen.isoformat() if device.last_seen else None,
        "status": device.status.value if hasattr(device, 'status') else None,
        "config": device.config,
        "group": device.group,
        "user": device.user,
        "ip": device.ip,
        "location": device.location
    }

@devices_router.post("/{device_id}/wake")
async def wake_device(device_id: str):
    """Wake device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device.status = models.DeviceStatus.ACTIVE
    device.last_seen = models.DatabaseConfig().SessionLocal().query(models.Device).filter(
        models.Device.device_id == device_id
    ).first().last_seen if models.DatabaseConfig().SessionLocal().query(models.Device).filter(
        models.Device.device_id == device_id
    ).first() else None
    
    return {"status": "ok", "device_id": device_id, "action": "wake"}

@devices_router.post("/{device_id}/sleep")
async def sleep_device(device_id: str):
    """Sleep device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device.status = models.DeviceStatus.SLEEP
    device.last_seen = models.DatabaseConfig().SessionLocal().query(models.Device).filter(
        models.Device.device_id == device_id
    ).first().last_seen if models.DatabaseConfig().SessionLocal().query(models.Device).filter(
        models.Device.device_id == device_id
    ).first() else None
    
    return {"status": "ok", "device_id": device_id, "action": "sleep"}

@devices_router.post("/{device_id}/eject")
async def eject_device(device_id: str):
    """Eject device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device.status = models.DeviceStatus.EJECT
    device.last_seen = models.DatabaseConfig().SessionLocal().query(models.Device).filter(
        models.Device.device_id == device_id
    ).first().last_seen if models.DatabaseConfig().SessionLocal().query(models.Device).filter(
        models.Device.device_id == device_id
    ).first() else None
    
    return {"status": "ok", "device_id": device_id, "action": "eject"}

@devices_router.post("/{device_id}/config")
async def configure_device(device_id: str):
    """Configure device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return {"status": "ok", "device_id": device_id, "action": "configure"}

# Log endpoints
@logs_router.get("/")
async def list_logs():
    """List all logs"""
    db = sessionmanager.get_db()
    logs = db.query(models.DeviceLog).all()
    db.close()
    return [{"log_id": l.log_id, "device_id": l.device_id, "type": l.log_type.value} for l in logs]

@logs_router.get("/{device_id}/logs")
async def get_device_logs(device_id: str):
    """Get logs for device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    logs = db.query(models.DeviceLog).filter(models.DeviceLog.device_id == device_id).all()
    db.close()
    return [{"log_id": l.log_id, "type": l.log_type.value, "timestamp": l.timestamp.isoformat()} for l in logs]

@logs_router.get("/{device_id}/logs/{log_type}")
async def get_log_type(device_id: str, log_type: str):
    """Get log type for device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    logs = db.query(models.DeviceLog).filter(
        models.DeviceLog.device_id == device_id,
        models.DeviceLog.log_type == models.LogType(log_type)
    ).all()
    db.close()
    return [{"log_id": l.log_id, "timestamp": l.timestamp.isoformat()} for l in logs]

@logs_router.get("/{device_id}/logs/{log_type}/{start}/{end}")
async def get_log_range(device_id: str, log_type: str, start: int, end: int):
    """Get log range for device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    logs = db.query(models.DeviceLog).filter(
        models.DeviceLog.device_id == device_id,
        models.DeviceLog.log_type == models.LogType(log_type)
    ).limit(end - start + 1).offset(start - 1).all()
    db.close()
    return [{"log_id": l.log_id, "timestamp": l.timestamp.isoformat()} for l in logs]

# Config endpoints
@config_router.post("/{device_id}/config")
async def config_push(device_id: str):
    """Push config to device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return {"status": "ok", "device_id": device_id, "action": "config_push"}

@config_router.get("/{device_id}/config/{config_type}")
async def config_pull(device_id: str, config_type: str):
    """Pull config from device"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return {"status": "ok", "device_id": device_id, "config_type": config_type, "config": device.config}

# Status endpoints
@status_router.get("/{device_id}/status")
async def get_device_status(device_id: str):
    """Get device status"""
    db = sessionmanager.get_db()
    device = db.query(models.Device).filter(models.Device.device_id == device_id).first()
    db.close()
    
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return {"device_id": device.device_id, "status": device.status.value if hasattr(device, 'status') else None}

# Group endpoints
@groups_router.get("/")
async def list_groups():
    """List all groups"""
    db = sessionmanager.get_db()
    groups = db.query(models.DeviceGroup).all()
    db.close()
    return [{"group_id": g.group_id, "name": g.name, "devices": len(g.devices)} for g in groups]

@groups_router.get("/{group_id}")
async def get_group(group_id: str):
    """Get group by ID"""
    db = sessionmanager.get_db()
    group = db.query(models.DeviceGroup).filter(models.DeviceGroup.group_id == group_id).first()
    db.close()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    return {"group_id": group.group_id, "name": group.name, "devices": group.devices}

# User endpoints
@users_router.get("/")
async def list_users():
    """List all users"""
    db = sessionmanager.get_db()
    users = db.query(models.DeviceUser).all()
    db.close()
    return [{"user_id": u.user_id, "username": u.username, "role": u.role} for u in users]

@users_router.get("/{user_id}")
async def get_user(user_id: str):
    """Get user by ID"""
    db = sessionmanager.get_db()
    user = db.query(models.DeviceUser).filter(models.DeviceUser.user_id == user_id).first()
    db.close()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"user_id": user.user_id, "username": user.username, "role": user.role}

# Re-export all routers
__all__ = [
    "health_router", "devices_router", "logs_router",
    "config_router", "status_router", "groups_router", "users_router",
    "routes"  # backward compatibility
]
