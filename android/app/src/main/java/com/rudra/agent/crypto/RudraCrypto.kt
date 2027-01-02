package com.rudra.agent.crypto

import java.math.BigInteger
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.Mac
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * Byte-compatible implementation of the Rudra session crypto:
 *  - X25519 ECDH over raw 32-byte key material. The Montgomery ladder is a
 *    pure-BigInteger port of RFC 7748 Section 5, verified byte-for-byte
 *    against the RFC 7748 Section 5.2 test vectors (the Android platform
 *    has no X25519 KeyFactory, so this avoids the JCA entirely).
 *  - HKDF-SHA256 (RFC 5869), info = "rudra/v1/session"
 *  - AES-256-GCM, frame = 12-byte random nonce || ciphertext+tag
 * Mirrors rudra/crypto.py on the server side.
 */
object RudraCrypto {

    const val HKDF_INFO = "rudra/v1/session"

    private val random = SecureRandom()

    fun randomBytes(n: Int): ByteArray = ByteArray(n).also { random.nextBytes(it) }

    fun randomNonce32(): ByteArray = randomBytes(32)

    // ---- X25519 (RFC 7748) ----

    private val P255 = BigInteger(
        "57896044618658097711785492504343953926634992332820282019728792003956564819949"
    )
    private val A24 = BigInteger.valueOf(121665)
    private val U_MASK = BigInteger.ONE.shiftLeft(255).subtract(BigInteger.ONE)
    private val P_MINUS_2 = P255.subtract(BigInteger.valueOf(2))

    fun x25519(scalarIn: ByteArray, uIn: ByteArray): ByteArray {
        require(scalarIn.size == 32) { "X25519 scalar must be 32 bytes" }
        require(uIn.size == 32) { "X25519 u-coordinate must be 32 bytes" }
        val clamped = scalarIn.copyOf()
        clamped[0] = (clamped[0].toInt() and 248).toByte()
        clamped[31] = (clamped[31].toInt() and 127 or 64).toByte()
        val scalar = BigInteger(1, clamped.reversedArray())
        val x1 = BigInteger(1, uIn.reversedArray()).and(U_MASK)
        var x2 = BigInteger.ONE
        var z2 = BigInteger.ZERO
        var x3 = x1
        var z3 = BigInteger.ONE
        var swap = false
        for (t in 254 downTo 0) {
            val kt = scalar.testBit(t)
            swap = swap xor kt
            if (swap) {
                val tx = x2; x2 = x3; x3 = tx
                val tz = z2; z2 = z3; z3 = tz
            }
            swap = kt
            val a = (x2 + z2).mod(P255)
            val aa = (a * a).mod(P255)
            val b = (x2 - z2).mod(P255)
            val bb = (b * b).mod(P255)
            val e = (aa - bb).mod(P255)
            val c = (x3 + z3).mod(P255)
            val d = (x3 - z3).mod(P255)
            val da = (d * a).mod(P255)
            val cb = (c * b).mod(P255)
            val daCb = (da - cb).mod(P255)
            val nX3 = ((da + cb) * (da + cb)).mod(P255)
            val nZ3 = (x1 * (daCb * daCb).mod(P255)).mod(P255)
            val nX2 = (aa * bb).mod(P255)
            val nZ2 = (e * (aa + A24 * e)).mod(P255)
            x3 = nX3; z3 = nZ3; x2 = nX2; z2 = nZ2
        }
        if (swap) {
            val tx = x2; x2 = x3; x3 = tx
            val tz = z2; z2 = z3; z3 = tz
        }
        return toFixed32Le((x2 * z2.modPow(P_MINUS_2, P255)).mod(P255))
    }

    private fun toFixed32Le(v: BigInteger): ByteArray {
        val be = v.toByteArray()
        val out = ByteArray(32)
        val off = 32 - be.size
        for (i in be.indices) out[off + i] = be[i]
        for (i in 0 until 16) {
            val tmp = out[i]
            out[i] = out[31 - i]
            out[31 - i] = tmp
        }
        return out
    }

    fun ecdhShared(privRaw: ByteArray, peerPubRaw: ByteArray): ByteArray =
        x25519(privRaw, peerPubRaw)

    // ---- HKDF-SHA256 (RFC 5869) ----

    fun hkdfSha256(ikm: ByteArray, salt: ByteArray, info: ByteArray, length: Int = 32): ByteArray {
        require(length in 1..255 * 32) { "hkdf length out of range" }
        val prk = hmacSha256(salt, ikm)
        var out = ByteArray(0)
        var t = ByteArray(0)
        var counter = 1
        while (out.size < length) {
            t = hmacSha256(prk, t + info + byteArrayOf(counter.toByte()))
            out += t
            counter++
        }
        return out.copyOf(length)
    }

    fun deriveSessionKey(eccdh: ByteArray, salt: ByteArray): ByteArray =
        hkdfSha256(eccdh, salt, HKDF_INFO.toByteArray(), 32)

    private fun hmacSha256(key: ByteArray, data: ByteArray): ByteArray {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(key, "HmacSHA256"))
        return mac.doFinal(data)
    }

    // ---- AES-256-GCM session cipher ----

    class SessionCipher(key: ByteArray) {
        private val aesKey: SecretKey

        init {
            require(key.size == 32) { "session key must be 32 bytes" }
            aesKey = SecretKeySpec(key, "AES")
        }

        fun seal(plaintext: ByteArray): ByteArray {
            val nonce = randomBytes(12)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.ENCRYPT_MODE, aesKey, GCMParameterSpec(128, nonce))
            val ct = cipher.doFinal(plaintext)
            return nonce + ct
        }

        fun open(sealed: ByteArray): ByteArray {
            if (sealed.size < 28) throw IllegalArgumentException("sealed frame too short")
            val nonce = sealed.copyOfRange(0, 12)
            val ct = sealed.copyOfRange(12, sealed.size)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE, aesKey, GCMParameterSpec(128, nonce))
            return cipher.doFinal(ct)
        }
    }
}
