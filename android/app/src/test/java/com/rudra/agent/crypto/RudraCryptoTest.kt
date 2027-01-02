package com.rudra.agent.crypto

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.fail
import org.junit.Test
import java.security.GeneralSecurityException
import javax.crypto.Cipher
import javax.crypto.Mac
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * JVM unit tests byte-verifying [RudraCrypto] against RFC 7748 §5.2
 * X25519 vectors, RFC 5869 HKDF test case 1, and independent JDK
 * AES-256-GCM cross-checks.
 */
class RudraCryptoTest {

    private fun hex(s: String): ByteArray =
        ByteArray(s.length / 2) { (s.substring(2 * it, 2 * it + 2).toInt(16)).toByte() }

    // ---- X25519: RFC 7748 section 5.2 test vectors ----

    @Test
    fun x25519Rfc7748Section52Vector1() {
        val scalar = hex("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4")
        val u = hex("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c")
        val expected = hex("c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552")
        assertArrayEquals(expected, RudraCrypto.x25519(scalar, u))
    }

    @Test
    fun x25519Rfc7748Section52Vector2() {
        val scalar = hex("4b66e9d4d1b4673c5ad22691957d6af5c11b6421e0ea01d42ca4169e7918ba0d")
        val u = hex("e5210f12786811d3f4b7959d0538ae2c31dbe7106fc03c3efc4cd549c715a493")
        val expected = hex("95cbde9476e8907d7aade45cb4b873f88b595a68799fa152e6f8f7647aac7957")
        assertArrayEquals(expected, RudraCrypto.x25519(scalar, u))
    }

    @Test
    fun x25519Rfc7748IterationVectors() {
        // RFC 7748 section 5.2 second vector type: k = u = 9; each iteration
        // sets k to the function result and u to the old value of k.
        val nine = ByteArray(32) { if (it == 0) 9 else 0 }
        var k = nine
        var u = nine
        repeat(1000) {
            val oldK = k
            k = RudraCrypto.x25519(k, u)
            u = oldK
        }
        assertArrayEquals(
            hex("684cf59ba83309552800ef566f2f4d3c1c3887c49360e3875f2eb94d99532c51"),
            k
        )
    }

    // ---- HKDF-SHA256: RFC 5869 test case 1 ----

    @Test
    fun hkdfSha256Rfc5869TestCase1() {
        val ikm = ByteArray(22) { 0x0b }
        val salt = hex("000102030405060708090a0b0c")
        val info = hex("f0f1f2f3f4f5f6f7f8f9")
        val expected = hex(
            "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4" +
                "c5bf34007208d5b887185865"
        )
        assertArrayEquals(expected, RudraCrypto.hkdfSha256(ikm, salt, info, 42))
    }

    // ---- AES-256-GCM session cipher ----

    @Test
    fun sessionCipherSealOpenRoundtrip() {
        val key = ByteArray(32) { it.toByte() }
        val cipher = RudraCrypto.SessionCipher(key)
        val plaintext = RudraCrypto.randomBytes(1024)
        val sealed = cipher.seal(plaintext)
        // Documented frame layout: nonce(12) || ciphertext || tag(16).
        assertEquals(12 + plaintext.size + 16, sealed.size)
        assertArrayEquals(plaintext, cipher.open(sealed))
    }

    @Test
    fun sessionCipherFrameVerifiesWithIndependentJdkGcm() {
        val key = ByteArray(32) { (it + 7).toByte() }
        val cipher = RudraCrypto.SessionCipher(key)
        val plaintext = RudraCrypto.randomBytes(512)
        val sealed = cipher.seal(plaintext)
        val nonce = sealed.copyOfRange(0, 12)
        val ctAndTag = sealed.copyOfRange(12, sealed.size)
        val dec = Cipher.getInstance("AES/GCM/NoPadding")
        dec.init(Cipher.DECRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(128, nonce))
        assertArrayEquals(plaintext, dec.doFinal(ctAndTag))

        // The tag must be exactly the final 16 bytes: stripping it must fail.
        val ctOnly = sealed.copyOfRange(12, sealed.size - 16)
        val dec2 = Cipher.getInstance("AES/GCM/NoPadding")
        dec2.init(Cipher.DECRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(128, nonce))
        try {
            dec2.doFinal(ctOnly)
            fail("GCM must reject a frame without its tag")
        } catch (expected: GeneralSecurityException) {
        }
    }

    @Test
    fun sessionCipherOpenRejectsTamperedFrame() {
        val key = ByteArray(32) { (it * 3).toByte() }
        val cipher = RudraCrypto.SessionCipher(key)
        val sealed = cipher.seal(RudraCrypto.randomBytes(256))

        val tamperedTag = sealed.copyOf()
        tamperedTag[tamperedTag.lastIndex] = (tamperedTag.lastIndex.toInt() xor 1).toByte()
        try {
            cipher.open(tamperedTag)
            fail("open must reject a tampered tag")
        } catch (expected: GeneralSecurityException) {
        }

        val tamperedCiphertext = sealed.copyOf()
        tamperedCiphertext[12] = (tamperedCiphertext[12].toInt() xor 1).toByte()
        try {
            cipher.open(tamperedCiphertext)
            fail("open must reject a tampered ciphertext")
        } catch (expected: GeneralSecurityException) {
        }
    }

    // ---- Protocol shape: session key derivation ----

    @Test
    fun deriveSessionKeyMatchesFromScratchHkdf() {
        // Mirrors the handshake: shared = X25519 output, salt = helloNonce(32) || serverNonce(32).
        val shared = hex("0102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f20")
        val salt = ByteArray(64) { (it + 1).toByte() }
        assertEquals(64, salt.size)
        assertArrayEquals(
            referenceHkdfSha256(shared, salt, RudraCrypto.HKDF_INFO.toByteArray(Charsets.UTF_8), 32),
            RudraCrypto.deriveSessionKey(shared, salt)
        )
    }

    // Independent in-test HKDF-SHA256 built on javax.crypto.Mac (RFC 5869 construction).
    private fun referenceHkdfSha256(ikm: ByteArray, salt: ByteArray, info: ByteArray, length: Int): ByteArray {
        fun hmac(key: ByteArray, data: ByteArray): ByteArray {
            val mac = Mac.getInstance("HmacSHA256")
            mac.init(SecretKeySpec(key, "HmacSHA256"))
            return mac.doFinal(data)
        }
        val prk = hmac(salt, ikm)
        val okm = ByteArray(length)
        var offset = 0
        var block = ByteArray(0)
        var counter = 1
        while (offset < length) {
            val input = ByteArray(block.size + info.size + 1)
            block.copyInto(input)
            info.copyInto(input, block.size)
            input[input.lastIndex] = counter.toByte()
            block = hmac(prk, input)
            val n = minOf(block.size, length - offset)
            block.copyInto(okm, offset, 0, n)
            offset += n
            counter++
        }
        return okm
    }
}
