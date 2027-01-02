package com.rudra.agent.protocol

import org.json.JSONObject
import java.security.MessageDigest
import java.util.Base64
import java.util.UUID

/**
 * Wire protocol constants and envelope helpers.
 * Envelope JSON is serialized with org.json JSONObject.toString(), which produces
 * the same compact key order as Python json.dumps(separators=(",",":")) for the
 * fixed field order used here (org.json keeps insertion order in the Map-backed store).
 */
object Protocol {
    const val VERSION = 1
    const val DEFAULT_CHUNK_SIZE = 256_000
    const val DEFAULT_HEARTBEAT_MS = 5_000L
    const val DEFAULT_TTL_MS = 30_000L

    // envelope types
    const val T_HEARTBEAT = "heartbeat"
    const val T_ACK = "ack"
    const val T_TASK = "task"
    const val T_TASK_RESULT = "task_result"
    const val T_CHUNK = "chunk"
    const val T_MODULE_LIST = "module_list"
    const val T_MODULE_LIST_REQ = "module_list_req"
    const val T_PERSIST = "persist"
    const val T_AGENT_REBOOT = "agent_reboot"

    // handshake types
    const val HS_HELLO = "hello"
    const val HS_WELCOME = "welcome"
    const val HS_REJECT = "reject"

    // result statuses
    const val S_OK = "ok"
    const val S_ERROR = "error"
    const val S_TIMEOUT = "timeout"
    const val S_UNSUPPORTED = "unsupported"

    const val APP_VERSION = "1.0.0"
    const val PLATFORM = "android"

    fun b64e(data: ByteArray): String = Base64.getEncoder().encodeToString(data)

    fun b64d(s: String): ByteArray = Base64.getDecoder().decode(s)

    fun sha256Hex(b: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(b).joinToString("") { "%02x".format(it) }
}

class Envelope(
    val id: String,
    val ts: Long,
    val src: String,
    val type: String,
    val replyTo: String?,
    val payload: JSONObject,
) {
    fun toJsonBytes(): ByteArray {
        val o = JSONObject()
        o.put("v", Protocol.VERSION)
        o.put("id", id)
        o.put("ts", ts)
        o.put("src", src)
        o.put("type", type)
        o.put("reply_to", replyTo ?: JSONObject.NULL)
        o.put("payload", payload)
        return o.toString().toByteArray(Charsets.UTF_8)
    }

    companion object {
        fun fromJson(raw: ByteArray): Envelope {
            val o = JSONObject(String(raw, Charsets.UTF_8))
            if (o.optInt("v", -1) != Protocol.VERSION) {
                throw IllegalArgumentException("bad envelope version ${o.optInt("v")}")
            }
            return Envelope(
                id = o.getString("id"),
                ts = o.optLong("ts", 0),
                src = o.optString("src", "?"),
                type = o.getString("type"),
                replyTo = if (o.isNull("reply_to")) null else o.optString("reply_to"),
                payload = o.optJSONObject("payload") ?: JSONObject(),
            )
        }
    }
}

fun makeEnvelope(type: String, payload: JSONObject, replyTo: String? = null, src: String = "agent"): Envelope =
    Envelope(UUID.randomUUID().toString(), System.currentTimeMillis(), src, type, replyTo, payload)

fun makeAck(replyTo: String, code: String = "ok", message: String? = null, src: String = "agent"): Envelope {
    val p = JSONObject()
    p.put("code", code)
    p.put("message", message ?: JSONObject.NULL)
    return makeEnvelope(Protocol.T_ACK, p, replyTo, src)
}

/**
 * Build the task_result payload + optional chunk parts, matching server/delivery expectations:
 *  - data == null        -> meta-only result, data_b64/sha256 null, size 0, chunks 0
 *  - data <= chunkSize   -> inline data_b64, chunks 0
 *  - data  > chunkSize   -> chunks = N, then N chunk envelopes with 1-based seq
 */
fun buildResult(
    taskId: String,
    status: String,
    code: String?,
    meta: JSONObject,
    data: ByteArray?,
    chunkSize: Int,
): Pair<JSONObject, List<Pair<Int, ByteArray>>> {
    fun payload(chunks: Int, dataB64: String?, sha: String?, size: Int): JSONObject {
        val p = JSONObject()
        p.put("task_id", taskId)
        p.put("status", status)
        p.put("code", code ?: JSONObject.NULL)
        p.put("meta", meta)
        p.put("data", JSONObject.NULL)
        p.put("data_b64", dataB64 ?: JSONObject.NULL)
        p.put("chunks", chunks)
        p.put("sha256", sha ?: JSONObject.NULL)
        p.put("size", size)
        return p
    }

    if (data == null) return payload(0, null, null, 0) to emptyList()
    val sha = Protocol.sha256Hex(data)
    if (data.size <= chunkSize) return payload(0, Protocol.b64e(data), sha, data.size) to emptyList()
    val parts = ArrayList<ByteArray>()
    for (i in data.indices step chunkSize) {
        parts.add(data.copyOfRange(i, minOf(i + chunkSize, data.size)))
    }
    return payload(parts.size, null, sha, data.size) to
        parts.mapIndexed { idx, part -> (idx + 1) to part }
}
