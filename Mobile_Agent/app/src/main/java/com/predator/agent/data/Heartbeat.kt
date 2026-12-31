package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Heartbeat - Keep-alive signal from device
 */
@Serializable
data class Heartbeat(
    val type: Protocol,
    val origin: Origin,
    val remote: Remote,
    val time: Time,
    val data: DeviceInfo
)
