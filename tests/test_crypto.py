"""Crypto tests: ECDH, HKDF key derivation, AES-256-GCM session cipher."""
import hashlib
import hmac

import pytest
from cryptography.exceptions import InvalidTag

from rudra import crypto


class TestECDH:
    def test_keypair_sizes(self):
        priv, pub = crypto.generate_keypair()
        assert len(priv) == 32
        assert len(pub) == 32

    def test_shared_secret_symmetric(self):
        a_priv, a_pub = crypto.generate_keypair()
        b_priv, b_pub = crypto.generate_keypair()
        assert crypto.ecdh_shared(a_priv, b_pub) == crypto.ecdh_shared(b_priv, a_pub)

    def test_distinct_peers_differ(self):
        a_priv, a_pub = crypto.generate_keypair()
        b_priv, b_pub = crypto.generate_keypair()
        c_priv, c_pub = crypto.generate_keypair()
        assert crypto.ecdh_shared(a_priv, b_pub) != crypto.ecdh_shared(a_priv, c_pub)


class TestHKDF:
    def test_known_answer(self):
        # Fixed inputs; recompute independently with HmacSHA256-style HKDF.
        ikm = bytes(range(32))
        salt = bytes(range(32, 64))
        got = crypto.derive_session_key(ikm, salt)
        assert len(got) == 32
        prk = hmac.new(salt, ikm, hashlib.sha256).digest()
        okm = hmac.new(prk, b"rudra/v1/session" + b"\x01", hashlib.sha256).digest()
        assert got == okm

    def test_salt_matters(self):
        ikm = bytes(32)
        assert crypto.derive_session_key(ikm, b"salt-a") != crypto.derive_session_key(ikm, b"salt-b")

    def test_ikm_matters(self):
        salt = bytes(32)
        assert crypto.derive_session_key(b"\x00" * 32, salt) != crypto.derive_session_key(b"\x01" + b"\x00" * 31, salt)


class TestSessionCipher:
    def test_roundtrip(self):
        key = crypto.random_nonce()
        c = crypto.SessionCipher(key)
        msg = b"hello rudra"
        assert c.open(c.seal(msg)) == msg

    def test_seal_layout(self):
        # nonce(12) || ciphertext || tag(16)  -> len = plain + 28
        key = crypto.random_nonce()
        c = crypto.SessionCipher(key)
        sealed = c.seal(b"abc")
        assert len(sealed) == len(b"abc") + crypto.NONCE_LEN + 16

    def test_tamper_fails(self):
        key = crypto.random_nonce()
        c = crypto.SessionCipher(key)
        sealed = bytearray(c.seal(b"abc"))
        sealed[-1] ^= 1
        with pytest.raises(InvalidTag):
            c.open(bytes(sealed))

    def test_wrong_key_fails(self):
        c = crypto.SessionCipher(crypto.random_nonce())
        other = crypto.SessionCipher(crypto.random_nonce())
        with pytest.raises(InvalidTag):
            c.open(other.seal(b"abc"))

    def test_short_frame(self):
        c = crypto.SessionCipher(crypto.random_nonce())
        with pytest.raises(ValueError):
            c.open(b"\x00" * 10)


class TestNonces:
    def test_length_and_uniqueness(self):
        ns = {crypto.random_nonce() for _ in range(100)}
        assert all(len(n) == crypto.NONCE_BYTES for n in ns)
        assert len(ns) == 100
