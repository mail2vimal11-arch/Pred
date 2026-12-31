package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Origin - Message origin type
 */
@Serializable
sealed class Origin {
    data object LOCAL : Origin()
    data object REMOTE : Origin()
}
