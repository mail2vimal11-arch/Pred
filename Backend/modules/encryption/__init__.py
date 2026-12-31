# Predator System - Encryption Module
# Version 1.0.0
# AES-256-GCM encryption for secure data transfer

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules
from Backend.modules.encryption.crypto import CryptoManager
from Backend.modules.encryption.keymanager import KeyManager
from Backend.modules.encryption.aes import AES256GCM

# Encryption configuration
from Shared.constants import (
    ENCRYPTION_ALGORITHM,
    ENCRYPTION_KEY_SIZE,
    ENCRYPTION_NONCE_SIZE
)

# Crypto manager instance
crypto_manager = CryptoManager()
key_manager = KeyManager()

# Encryption functions
def encrypt(data: str, key: str = None) -> dict:
    """
    Encrypt data using AES-256-GCM
    
    Args:
        data: Data to encrypt (string or bytes)
        key: Encryption key (optional, will be generated if not provided)
        
    Returns:
        dict: {"ciphertext": str, "iv": str, "tag": str, "key": str}
    """
    if not key:
        key = key_manager.generate_key()
    
    result = crypto_manager.encrypt(data, key)
    return {
        "ciphertext": result["ciphertext"],
        "iv": result["iv"],
        "tag": result["tag"],
        "key": key
    }

def decrypt(data: dict, key: str = None) -> str:
    """
    Decrypt data using AES-256-GCM
    
    Args:
        data: Encrypted data dict {"ciphertext": str, "iv": str, "tag": str}
        key: Encryption key (optional, will be retrieved if not provided)
        
    Returns:
        str: Decrypted data
    """
    if not key:
        key = key_manager.get_key()
    
    result = crypto_manager.decrypt(data, key)
    return result["plaintext"]

def generate_key() -> str:
    """
    Generate a new encryption key
    
    Returns:
        str: 32-byte (256-bit) key in hex format
    """
    return key_manager.generate_key()

def get_key() -> str:
    """
    Get the current encryption key
    
    Returns:
        str: 32-byte (256-bit) key in hex format
    """
    return key_manager.get_key()

def rotate_key() -> str:
    """
    Rotate to a new encryption key
    
    Returns:
        str: New 32-byte (256-bit) key in hex format
    """
    return key_manager.rotate_key()

def generate_nonce() -> bytes:
    """
    Generate a new nonce
    
    Returns:
        bytes: 12-byte (96-bit) nonce
    """
    return crypto_manager.generate_nonce()
