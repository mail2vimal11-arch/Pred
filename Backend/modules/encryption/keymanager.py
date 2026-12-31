# Predator System - Encryption Key Manager
# Version 1.0.0

import os
import base64
import json
import uuid
from typing import Optional

class KeyManager:
    """Key manager for Predator System"""
    
    def __init__(self, key_path: str = None):
        self.key_path = key_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "databases", "encryption_keys.json"
        )
        self.keys: dict = {}
        self.current_key: str = None
        self.load_keys()
    
    def load_keys(self) -> dict:
        """Load encryption keys from file"""
        if os.path.exists(self.key_path):
            try:
                with open(self.key_path, "r") as f:
                    self.keys = json.load(f)
            except:
                self.keys = {}
        return self.keys
    
    def save_keys(self) -> bool:
        """Save encryption keys to file"""
        try:
            with open(self.key_path, "w") as f:
                json.dump(self.keys, f, indent=2)
            return True
        except:
            return False
    
    def generate_key(self) -> str:
        """
        Generate a new encryption key
        
        Returns:
            str: 32-byte (256-bit) key in hex format
        """
        key = os.urandom(32).hex()
        key_id = str(uuid.uuid4())
        
        self.keys[key_id] = {
            "key": key,
            "algorithm": "AES-256-GCM",
            "size": 32,
            "created": os.urandom(8).hex(),
            "version": "1.0.0"
        }
        
        # Set as current if not exists
        if not self.current_key:
            self.current_key = key_id
        
        self.save_keys()
        return key
    
    def get_key(self) -> str:
        """
        Get the current encryption key
        
        Returns:
            str: 32-byte (256-bit) key in hex format
        """
        if not self.current_key:
            self.current_key = self.keys.get(str(uuid.uuid4()), {}).get("key", "")
            self.save_keys()
        return self.current_key
    
    def rotate_key(self) -> str:
        """
        Rotate to a new encryption key
        
        Returns:
            str: New 32-byte (256-bit) key in hex format
        """
        new_key = self.generate_key()
        self.current_key = self.keys.get(str(uuid.uuid4()), {}).get("key", new_key)
        return self.current_key
    
    def get_keys(self) -> list:
        """Get all encryption keys"""
        return list(self.keys.values())
