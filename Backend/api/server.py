# Predator System - Main C2 Server
# Version 1.0.0
# The Command & Control server for the Predator surveillance framework

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules
from Backend.api.routers import (
    routes,
    health_router,
    devices_router,
    logs_router,
    config_router,
    status_router,
    groups_router,
    users_router,
    handle_protocol
)
from Backend.databases import models, sessionmanager, DatabaseConfig, init_db, get_db, get_session
from Backend.modules.audio import start_recording, stream_audio, stop_recording, stop_streaming
from Backend.modules.encryption import encrypt, decrypt, generate_key

# Server configuration
from Shared.constants import (
    API_VERSION,
    API_PREFIX,
    HEARTBEAT_INTERVAL,
    HEARTBEAT_TIMEOUT,
    NETWORK_BUFFER_SIZE,
    NETWORK_TIMEOUT
)

# Server instance
server = None

def create_server(host: str = "0.0.0.0", port: int = 8080) -> dict:
    """
    Create and configure the server
    
    Args:
        host: Server host
        port: Server port
        
    Returns:
        dict: Server configuration
    """
    global server
    
    from Backend.api import api
    
    server = api.create_app(host, port)
    
    print(f"[SERVER] Created server on {host}:{port}")
    print(f"[SERVER] API Version: {API_VERSION}")
    print(f"[SERVER] Heartbeat Interval: {HEARTBEAT_INTERVAL}s")
    print(f"[SERVER] Heartbeat Timeout: {HEARTBEAT_TIMEOUT}s")
    
    return {
        "status": "created",
        "host": host,
        "port": port,
        "api_version": API_VERSION
    }

def run_server(host: str = "0.0.0.0", port: int = 8080) -> dict:
    """
    Run the server
    
    Args:
        host: Server host
        port: Server port
        
    Returns:
        dict: Server status
    """
    global server
    
    server = create_server(host, port)
    
    print(f"[SERVER] Starting server on {host}:{port}")
    print(f"[SERVER] Press Ctrl+C to stop")
    
    # Run server
    from Backend.api.server import server as uvicorn_server
    uvicorn_server.run()
    
    return {
        "status": "running",
        "host": host,
        "port": port
    }

def stop_server() -> dict:
    """
    Stop the server
    
    Returns:
        dict: Server status
    """
    global server
    
    if server:
        server.shutdown()
        print("[SERVER] Server stopped")
    
    return {
        "status": "stopped"
    }

# Global database config
db_config = DatabaseConfig()

def init_database(db_url: str = None):
    """
    Initialize database
    
    Args:
        db_url: Database URL (optional)
    """
    db_config.init_database(db_url or "sqlite:///predator.db")
    print("[DB] Initialized")

def get_session():
    """
    Get database session
    
    Returns:
        Database session
    """
    return db_config.get_session()

# Server endpoints
ENDPOINTS = {
    "/health/live": "Health check (live)",
    "/health/ready": "Health check (ready)",
    "/health/version": "Health check (version)",
    f"{API_PREFIX}/{API_VERSION}/devices": "List devices",
    f"{API_PREFIX}/{API_VERSION}/devices/{{device_id}}": "Get device",
    f"{API_PREFIX}/{API_VERSION}/devices/{{device_id}}/wake": "Wake device",
    f"{API_PREFIX}/{API_VERSION}/devices/{{device_id}}/sleep": "Sleep device",
    f"{API_PREFIX}/{API_VERSION}/devices/{{device_id}}/eject": "Eject device",
    f"{API_PREFIX}/{API_VERSION}/devices/{{device_id}}/config": "Configure device",
    f"{API_PREFIX}/{API_VERSION}/logs": "List logs",
    f"{API_PREFIX}/{API_VERSION}/logs/{{device_id}}/logs": "Get device logs",
    f"{API_PREFIX}/{API_VERSION}/logs/{{device_id}}/logs/{{log_type}}": "Get log type",
    f"{API_PREFIX}/{API_VERSION}/logs/{{device_id}}/logs/{{log_type}}/{{start}}/{{end}}": "Get log range",
    f"{API_PREFIX}/{API_VERSION}/config/{{device_id}}/config": "Configure device",
    f"{API_PREFIX}/{API_VERSION}/config/{{device_id}}/config/{{config_type}}": "Get config",
    f"{API_PREFIX}/{API_VERSION}/status/{{device_id}}/status": "Get device status",
    f"{API_PREFIX}/{API_VERSION}/groups": "List groups",
    f"{API_PREFIX}/{API_VERSION}/groups/{{group_id}}": "Get group",
    f"{API_PREFIX}/{API_VERSION}/users": "List users",
    f"{API_PREFIX}/{API_VERSION}/users/{{user_id}}": "Get user"
}

def get_endpoints() -> dict:
    """
    Get all endpoints
    
    Returns:
        dict: Endpoint definitions
    """
    return ENDPOINTS
