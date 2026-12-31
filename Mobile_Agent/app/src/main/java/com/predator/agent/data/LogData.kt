package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * LogData - General log data from device
 */
@Serializable
data class LogData(
    val type: Protocol,
    val origin: Origin,
    val remote: Remote,
    val time: Time,
    val data: String
)
