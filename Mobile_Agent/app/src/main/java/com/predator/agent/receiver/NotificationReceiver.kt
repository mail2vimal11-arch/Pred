package com.predator.agent.receiver

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log

/**
 * NotificationReceiver - Receives notification broadcasts
 */
class NotificationReceiver : BroadcastReceiver() {
    companion object {
        private const val TAG = "NotificationReceiver"
    }

    override fun onReceive(context: Context?, intent: Intent?) {
        if (intent == null) return

        val action = intent.action

        if (action == "com.predator.agent.NOTIFICATION_UPDATE") {
            Log.d(TAG, "Notification update received")
        }
    }
}
