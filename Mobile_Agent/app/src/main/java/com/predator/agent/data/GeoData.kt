package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * GeoData - GPS location data from device
 */
@Serializable
data class GeoData(
    val type: Protocol,
    val origin: Origin,
    val remote: Remote,
    val time: Time,
    val data: Location
)
