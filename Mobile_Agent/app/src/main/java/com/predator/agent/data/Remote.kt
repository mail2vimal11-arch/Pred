package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Remote - Remote connection info
 */
@Serializable
data class Remote(
    val type: RemoteType,
    val address: String,
    val port: Int
)

/**
 * RemoteType - Remote connection type
 */
enum class RemoteType {
    IP,
    DOMAIN
}
