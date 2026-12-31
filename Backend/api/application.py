# Predator System - API Application
# Version 1.0.0
# FastAPI application for Predator C2 Server

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules
from Backend.api.routers import (
    health_router as routes,
    devices_router,
    logs_router,
    config_router,
    status_router,
    groups_router,
    users_router,
    handle_protocol
)
from Backend.databases import models, sessionmanager, DatabaseConfig
from Backend.modules.audio import start_recording, stream_audio, stop_recording, stop_streaming
from Backend.modules.encryption import encrypt, decrypt, generate_key

# API version
from Shared.constants import API_VERSION

# Server instance
server = None

def create_app(host: str = "0.0.0.0", port: int = 8080) -> "FastAPI":
    """
    Create FastAPI application
    
    Args:
        host: Server host
        port: Server port
        
    Returns:
        FastAPI instance
    """
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from Backend.api import routes as api_routes
    from Backend.api import routes as health_routes
    from Backend.api import routes as devices_routes
    from Backend.api import routes as logs_routes
    from Backend.api import routes as config_routes
    from Backend.api import routes as status_routes
    from Backend.api import routes as groups_routes
    from Backend.api import routes as users_routes
    
    # Create app
    app = FastAPI(
        title="Predator C2 Server",
        version="1.0.0",
        description="Command & Control Server for Predator Surveillance Framework",
        docs_url=f"{API_VERSION}/docs",
        redoc_url=f"{API_VERSION}/redoc",
        openapi_url=f"{API_VERSION}/openapi.json",
        terms_of_service=f"{API_VERSION}/terms"
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Register routes
    app.include_router(
        api_routes.routes,
        prefix=f"/{API_VERSION}/health",
        tags=["Health"]
    )
    app.include_router(
        devices_routes.routes,
        prefix=f"/{API_VERSION}/devices",
        tags=["Devices"]
    )
    app.include_router(
        logs_routes.routes,
        prefix=f"/{API_VERSION}/logs",
        tags=["Logs"]
    )
    app.include_router(
        config_routes.routes,
        prefix=f"/{API_VERSION}/config",
        tags=["Config"]
    )
    app.include_router(
        status_routes.routes,
        prefix=f"/{API_VERSION}/status",
        tags=["Status"]
    )
    app.include_router(
        groups_routes.routes,
        prefix=f"/{API_VERSION}/groups",
        tags=["Groups"]
    )
    app.include_router(
        users_routes.routes,
        prefix=f"/{API_VERSION}/users",
        tags=["Users"]
    )
    
    print(f"[API] Created FastAPI app")
    print(f"[API] Host: {host}, Port: {port}")
    print(f"[API] Docs: http://localhost:{port}/{API_VERSION}/docs")
    
    return app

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
    return handle_protocol(protocol, payload, headers)

# Encryption
def encrypt_data(data: str, key: str = None) -> dict:
    """
    Encrypt data using AES-256-GCM
    
    Args:
        data: Data to encrypt
        key: Encryption key (optional)
        
    Returns:
        dict: Encrypted data
    """
    return encrypt(data, key)

def decrypt_data(data: dict, key: str = None) -> str:
    """
    Decrypt data using AES-256-GCM
    
    Args:
        data: Encrypted data
        key: Encryption key (optional)
        
    Returns:
        str: Decrypted data
    """
    return decrypt(data, key)
