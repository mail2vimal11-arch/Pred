package com.predator.agent.data

import kotlinx.serialization.Serializable

/**
 * Protocol - Message type for C2 communication
 */
@Serializable
sealed class Protocol {
    data object HEARTBEAT : Protocol()
    data object LOGS : Protocol()
    data object GEO : Protocol()
    data object CONFIG : Protocol()
    data object AUDIO : Protocol()
    data object KEYSTROKE : Protocol()
    data object SCREENSHOT : Protocol()
    data object APP_LIST : Protocol()
    data object CONTACTS : Protocol()
    data object CALL_LOG : Protocol()
    data object SMS : Protocol()
    data object FILE : Protocol()
    data object STATUS : Protocol()
}
