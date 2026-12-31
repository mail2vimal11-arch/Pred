# Predator System - Encryption AES Module
# Version 1.0.0

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import base64

class AES256GCM:
    """AES-256-GCM encryption wrapper"""
    
    def __init__(self, key: bytes, nonce: bytes = None):
        self.key = key
        self.nonce = nonce or get_random_bytes(12)
        self.cipher = AES.new(key, AES.MODE_GCM, nonce=self.nonce)
    
    def encrypt(self, plaintext: bytes) -> dict:
        """Encrypt data"""
        ciphertext, tag = self.cipher.encrypt_and_digest(plaintext)
        return {
            "ciphertext": base64.b64encode(ciphertext).decode(),
            "iv": base64.b64encode(self.nonce).decode(),
            "tag": base64.b64encode(tag).decode()
        }
    
    def decrypt(self, data: dict) -> bytes:
        """Decrypt data"""
        cipher = AES.new(self.key, AES.MODE_GCM, nonce=base64.b64decode(data["iv"]))
        ciphertext = base64.b64decode(data["ciphertext"])
        tag = base64.b64decode(data["tag"])
        plaintext = cipher.decrypt_and_verify(ciphertext, tag)
        return plaintext
