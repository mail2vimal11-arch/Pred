package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Location - GPS location data from device
 */
@Serializable
data class Location(
    val type: Protocol,
    val origin: Origin,
    val remote: Remote,
    val time: Time,
    val data: LocationData
)
