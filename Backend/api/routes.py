# Predator System - API Routes
# Version 1.0.0
# Core API endpoint handlers

from datetime import datetime, timedelta
from typing import List, Dict, Optional
from Backend.databases import models, sessionmanager
from Backend.modules.encryption import encrypt, decrypt
import json

# Base routes
health_endpoint = "/health"
health_endpoint += "/live"
health_endpoint += "/ready"
health_endpoint += "/version"

# Device routes
devices_endpoint = "/devices"
devices_endpoint += "/{device_id}"
devices_endpoint += "/{device_id}/wake"
devices_endpoint += "/{device_id}/sleep"
devices_endpoint += "/{device_id}/eject"
devices_endpoint += "/{device_id}/config"

# Log routes
logs_endpoint = "/logs"
logs_endpoint += "/{device_id}/logs"
logs_endpoint += "/{device_id}/logs/{log_type}"
logs_endpoint += "/{device_id}/logs/{log_type}/{start}/{end}"

# Config routes
config_endpoint = "/config"
config_endpoint += "/{device_id}/config"
config_endpoint += "/{device_id}/config/{config_type}"

# Status routes
status_endpoint = "/status"
status_endpoint += "/{device_id}/status"

# Group routes
groups_endpoint = "/groups"
groups_endpoint += "/{group_id}"

# User routes
users_endpoint = "/users"
users_endpoint += "/{user_id}"

# Protocol handlers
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
        device.last_seen = datetime.utcnow()
        device.status = models.DeviceStatus.ACTIVE
        
        db.add(device)
        db.commit()
        
        response = {
            "status": "ok",
            "module": "heartbeat",
            "device_id": device_id,
            "last_seen": device.last_seen.isoformat(),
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
            device.last_seen = datetime.utcnow()
        
        response = {
            "status": "ok",
            "module": "status",
            "device_id": device_id,
            "last_seen": device.last_seen.isoformat(),
            "status": device.status.value
        }
        
        db.commit()
        db.close()
        return (200, {}, json.dumps(response))
        
    except Exception as e:
        db = sessionmanager.get_db() if 'db' not in locals() else db
        db.close()
        return (500, {}, json.dumps({"error": str(e)}))
