package com.rudra.agent

import android.content.Context
import org.json.JSONObject
import java.io.File

data class Identity(
    val agentId: String,
    val agentKey: String,
    val agentPriv: String,
    val c2Url: String,
    val httpBase: String,
    val label: String,
    val bootCount: Int = 0,
) {
    companion object {
        const val FILE = "identity.json"

        fun file(ctx: Context): File = File(ctx.filesDir, FILE)

        fun load(ctx: Context): Identity? {
            val f = file(ctx)
            if (!f.exists()) return null
            return try {
                val o = JSONObject(f.readText())
                Identity(
                    o.getString("agent_id"),
                    o.getString("agent_key"),
                    o.getString("agent_priv"),
                    o.getString("c2_url"),
                    o.optString("http_base", ""),
                    o.optString("label", "agent"),
                    o.optInt("boot_count", 0),
                )
            } catch (e: Exception) {
                null
            }
        }

        fun save(ctx: Context, id: Identity) {
            val o = JSONObject()
            o.put("agent_id", id.agentId)
            o.put("agent_key", id.agentKey)
            o.put("agent_priv", id.agentPriv)
            o.put("c2_url", id.c2Url)
            o.put("http_base", id.httpBase)
            o.put("label", id.label)
            o.put("boot_count", id.bootCount)
            o.put("persist_installed", true)
            o.put("persist_at", System.currentTimeMillis())
            file(ctx).writeText(o.toString(2))
        }
    }
}
