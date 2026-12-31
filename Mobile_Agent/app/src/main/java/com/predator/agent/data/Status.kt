package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Status - Device status for C2 server
 */
@Serializable
data class Status(
    val type: StatusType,
    val origin: Origin,
    val remote: Remote
)

/**
 * StatusType - Status type
 */
enum class StatusType {
    CONNECTED,
    DISCONNECTED,
    BUSY,
    PENDING
}
