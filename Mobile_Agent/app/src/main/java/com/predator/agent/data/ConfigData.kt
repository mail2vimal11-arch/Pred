package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * ConfigData - Configuration data from device
 */
@Serializable
data class ConfigData(
    val type: Protocol,
    val origin: Origin,
    val remote: Remote,
    val time: Time,
    val data: String
)
