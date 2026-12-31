package com.predator.agent.receiver

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log
import com.predator.agent.service.C2Service

/**
 * BootReceiver - Receives boot completed broadcast
 * Restarts C2 service on device boot
 */
class BootReceiver : BroadcastReceiver() {
    companion object {
        private const val TAG = "BootReceiver"
    }

    override fun onReceive(context: Context?, intent: Intent?) {
        if (intent == null) return

        val action = intent.action
        if (action == Intent.ACTION_BOOT_COMPLETED ||
            action == Intent.ACTION_QUICKBOOT_POWERON
        ) {
            Log.d(TAG, "Boot completed - restarting C2 service")
            Intent(context, C2Service::class.java).also {
                context.startService(it)
            }
        }
    }
}
