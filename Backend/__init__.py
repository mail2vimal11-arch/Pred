# Predator System - Main Python File
# Version 1.0.0
# Entry point for the C2 Server

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules
from Backend.api.application import create_app, init_database, get_session, handle_protocol, encrypt_data, decrypt_data
from Backend.api.server import create_server, run_server, stop_server
from Backend.databases import models, sessionmanager, DatabaseConfig, init_db, get_db, get_session
from Backend.modules.audio import start_recording, stream_audio, stop_recording, stop_streaming
from Backend.modules.encryption import encrypt, decrypt, generate_key, get_key, rotate_key, generate_nonce

# API version
from Shared.constants import API_VERSION

# Server instance
server = None

# Module-level reference
Backend = None

def create_c2_server(host: str = "0.0.0.0", port: int = 8080) -> dict:
    """
    Create and configure the C2 server
    
    Args:
        host: Server host
        port: Server port
        
    Returns:
        dict: Server configuration
    """
    app = create_app(host, port)
    
    print(f"[C2] Created server on {host}:{port}")
    print(f"[C2] API Version: {API_VERSION}")
    print(f"[C2] Docs: http://localhost:{port}/{API_VERSION}/docs")
    
    return {
        "status": "created",
        "host": host,
        "port": port,
        "api_version": API_VERSION
    }

def run_c2_server(host: str = "0.0.0.0", port: int = 8080) -> dict:
    """
    Run the C2 server
    
    Args:
        host: Server host
        port: Server port
        
    Returns:
        dict: Server status
    """
    create_c2_server(host, port)
    
    print(f"[C2] Starting server on {host}:{port}")
    print(f"[C2] Press Ctrl+C to stop")
    
    # Run server (blocking)
    from Backend.api import server as uvicorn_server
    uvicorn_server.run()
    
    return {
        "status": "running",
        "host": host,
        "port": port
    }

def stop_c2_server() -> dict:
    """
    Stop the C2 server
    
    Returns:
        dict: Server status
    """
    if server:
        server.shutdown()
        print("[C2] Server stopped")
    
    return {
        "status": "stopped"
    }

# Global database config
db_config = DatabaseConfig()

def init_c2_database(db_url: str = None):
    """
    Initialize C2 database
    
    Args:
        db_url: Database URL (optional)
    """
    db_config.init_database(db_url or "sqlite:///predator.db")
    print("[DB] Initialized")

def get_c2_session():
    """
    Get C2 database session
    
    Returns:
        Database session
    """
    return db_config.get_session()

# Protocol handler
def handle_c2_protocol(protocol: str, payload: str, headers: dict) -> tuple:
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
def encrypt_c2_data(data: str, key: str = None) -> dict:
    """
    Encrypt data using AES-256-GCM
    
    Args:
        data: Data to encrypt
        key: Encryption key (optional)
        
    Returns:
        dict: Encrypted data
    """
    return encrypt_data(data, key)

def decrypt_c2_data(data: dict, key: str = None) -> str:
    """
    Decrypt data using AES-256-GCM
    
    Args:
        data: Encrypted data
        key: Encryption key (optional)
        
    Returns:
        str: Decrypted data
    """
    return decrypt_data(data, key)
