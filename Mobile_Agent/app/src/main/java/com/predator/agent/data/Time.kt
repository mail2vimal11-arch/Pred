package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Time - Message timestamp
 */
@Serializable
data class Time(
    val type: TimeType,
    val timestamp: Long,
    val time: TimeFormat
)

/**
 * TimeType - Timestamp type
 */
enum class TimeType {
    EPOCH,
    UNIX
}

/**
 * TimeFormat - Timestamp format
 */
enum class TimeFormat {
    MILIS,
    SECS
}
