package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * LocationData - Actual location coordinates
 */
@Serializable
data class LocationData(
    val latitude: Double,
    val longitude: Double,
    val accuracy: Double,
    val altitude: Double,
    val bearing: Double,
    val speed: Double,
    val time: Long,
    val provider: String,
    val source: Int,
    val isMock: Boolean
)
