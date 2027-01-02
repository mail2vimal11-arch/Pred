"""Rudra session cryptography.

Per-connection session key via X25519 ECDH + HKDF-SHA256, AES-256-GCM sealing.
Reference implementation of docs/PROTOCOL.md section 2/3.
"""
from __future__ import annotations

import os
import secrets

from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

HKDF_INFO = b"rudra/v1/session"
NONCE_LEN = 12
KEY_LEN = 32
NONCE_BYTES = 32


def generate_keypair() -> tuple[bytes, bytes]:
    """Return (private, public) as raw 32-byte values (X25519)."""
    priv = X25519PrivateKey.generate()
    pub = priv.public_key()
    return _raw(priv), _raw(pub)


def public_key_from_raw(raw: bytes) -> X25519PublicKey:
    return X25519PublicKey.from_public_bytes(raw)


def private_key_from_raw(raw: bytes) -> X25519PrivateKey:
    return X25519PrivateKey.from_private_bytes(raw)


def ecdh_shared(priv_raw: bytes, peer_pub_raw: bytes) -> bytes:
    shared = private_key_from_raw(priv_raw).exchange(
        public_key_from_raw(peer_pub_raw)
    )
    return shared


def derive_session_key(eccdh: bytes, salt: bytes) -> bytes:
    """HKDF-SHA256(ikm=eccdh, salt=salt, info=HKDF_INFO, length=32)."""
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=KEY_LEN,
        salt=salt,
        info=HKDF_INFO,
    )
    return hkdf.derive(eccdh)


def _raw(key) -> bytes:
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        PublicFormat,
        PrivateFormat,
        NoEncryption,
    )

    if isinstance(key, X25519PrivateKey):
        return key.private_bytes(
            Encoding.Raw, PrivateFormat.Raw, NoEncryption()
        )
    return key.public_bytes(Encoding.Raw, PublicFormat.Raw)


class SessionCipher:
    """AES-256-GCM sealing with a fresh 12-byte nonce per message.

    Wire format: nonce(12) || ciphertext || tag(16).
    """

    def __init__(self, key: bytes):
        if len(key) != KEY_LEN:
            raise ValueError(f"session key must be {KEY_LEN} bytes")
        self._aead = AESGCM(key)

    def seal(self, plaintext: bytes) -> bytes:
        nonce = os.urandom(NONCE_LEN)
        return nonce + self._aead.encrypt(nonce, plaintext, None)

    def open(self, sealed: bytes) -> bytes:
        if len(sealed) < NONCE_LEN + 16:
            raise ValueError("sealed frame too short")
        nonce, ct = sealed[:NONCE_LEN], sealed[NONCE_LEN:]
        return self._aead.decrypt(nonce, ct, None)


def random_nonce() -> bytes:
    return secrets.token_bytes(NONCE_BYTES)
