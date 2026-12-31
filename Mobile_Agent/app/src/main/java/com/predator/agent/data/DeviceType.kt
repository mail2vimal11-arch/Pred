package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * DeviceType - Device type for C2 communication
 */
@Serializable
enum class DeviceType {
    ANDROID,
    iOS
}
