package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * DeviceStatus - Device status type
 */
enum class DeviceStatus {
    ACTIVE,
    INACTIVE,
    PENDING,
    CONNECTED,
    DISCONNECTED,
    BUSY,
    ERROR
}
