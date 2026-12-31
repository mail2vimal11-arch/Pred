#!/usr/bin/env python
# Predator System - Main Entry Point
# Version 1.0.0
# Command Line Interface for the C2 Server

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

import sys
import argparse
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Core modules
from Backend.api.application import create_app, init_database, get_session, handle_protocol, encrypt_data, decrypt_data
from Backend.api.server import create_server, run_server, stop_server
from Backend.databases import models, sessionmanager, DatabaseConfig, init_db, get_db, get_session
from Backend.modules.audio import start_recording, stream_audio, stop_recording, stop_streaming
from Backend.modules.encryption import encrypt, decrypt, generate_key, get_key, rotate_key, generate_nonce

# API version
from Shared.constants import API_VERSION

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="Predator C2 Server")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=8080, help="Server port")
    parser.add_argument("--database", type=str, default="sqlite:///predator.db", help="Database URL")
    parser.add_argument("--init", action="store_true", help="Initialize database")
    parser.add_argument("--run", action="store_true", help="Run server")
    parser.add_argument("--stop", action="store_true", help="Stop server")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("PREDATOR C2 SERVER")
    print(f"Version: 1.0.0")
    print("=" * 60)
    
    # Initialize database
    if args.init:
        init_database(args.database)
        print("[DB] Database initialized")
    
    # Run or stop server
    if args.run:
        create_c2_server(args.host, args.port)
        run_server(args.host, args.port)
    elif args.stop:
        stop_c2_server()
    
    print("[C2] Server stopped")

if __name__ == "__main__":
    main()
