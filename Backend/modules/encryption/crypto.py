# Predator System - Encryption Crypto Manager
# Version 1.0.0

import os
import base64
import json
from typing import Optional
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

class CryptoManager:
    """Crypto manager for Predator System"""
    
    def __init__(self, algorithm: str = "AES-256-GCM", 
                 key_size: int = 32, 
                 nonce_size: int = 12):
        self.algorithm = algorithm
        self.key_size = key_size
        self.nonce_size = nonce_size
    
    def encrypt(self, plaintext: str, key: str) -> dict:
        """
        Encrypt plaintext using AES-256-GCM
        
        Args:
            plaintext: Data to encrypt
            key: 32-byte encryption key
        
        Returns:
            dict: {"ciphertext": str, "iv": str, "tag": str}
        """
        cipher = AES.new(key, AES.MODE_GCM, nonce=generate_nonce())
        ciphertext, tag = cipher.encrypt_and_digest(plaintext.encode())
        
        return {
            "ciphertext": base64.b64encode(ciphertext).decode(),
            "iv": base64.b64encode(cipher.nonce).decode(),
            "tag": base64.b64encode(tag).decode()
        }
    
    def decrypt(self, data: dict, key: str) -> str:
        """
        Decrypt ciphertext using AES-256-GCM
        
        Args:
            data: {"ciphertext": str, "iv": str, "tag": str}
            key: 32-byte encryption key
        
        Returns:
            str: Decrypted plaintext
        """
        cipher = AES.new(key, AES.MODE_GCM, nonce=base64.b64decode(data["iv"]))
        ciphertext = base64.b64decode(data["ciphertext"])
        tag = base64.b64decode(data["tag"])
        
        plaintext = cipher.decrypt_and_verify(ciphertext, tag)
        return plaintext.decode()
    
    def generate_nonce(self) -> bytes:
        """Generate a new nonce"""
        return get_random_bytes(self.nonce_size)

def generate_nonce() -> bytes:
    """
    Generate a new nonce
    
    Returns:
        bytes: 12-byte (96-bit) nonce
    """
    return get_random_bytes(12)
