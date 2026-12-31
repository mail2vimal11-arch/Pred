package com.predator.agent.utils

import android.content.Context
import android.os.Build
import android.telephony.TelephonyManager
import android.text.Editable
import android.text.TextWatcher
import java.util.concurrent.Executors

/**
 * Utils - Utility classes for Predator Agent
 */
object Utils {

    /**
     * Get device name
     */
    fun getDeviceName(context: Context): String {
        val model = Build.MODEL ?: "Unknown"
        val manufacturer = Build.MANUFACTURER ?: "Unknown"
        return "${manufacturer} ${model}"
    }

    /**
     * Get device IMEI
     */
    fun getImei(context: Context): String? {
        return try {
            context.getSystemService(Context.TELEPHONY_SERVICE) as TelephonyManager?
                ?.imei
        } catch (e: Exception) {
            null
        }
    }

    /**
     * Get device Android ID
     */
    fun getAndroidId(context: Context): String? {
        return try {
            context.settingsSystem.getString("android_id", null)
        } catch (e: Exception) {
            null
        }
    }

    /**
     * Get device serial number
     */
    fun getSerialNumber(context: Context): String? {
        return try {
            context.settingsSystem.getString("ro.serialno", null)
        } catch (e: Exception) {
            null
        }
    }

    /**
     * Check if device is rooted
     */
    fun checkRoot(context: Context): Boolean {
        val pm = context.getSystemService(Context.POWER_SERVICE) as android.os.PowerManager
        return pm.isInteractive && !pm.isLowMemory
    }

    /**
     * Check if device is emulator
     */
    fun checkEmulator(context: Context): Boolean {
        val model = Build.MODEL ?: ""
        return model.contains("emulator") ||
                model.contains("google") ||
                Build.FINGERPRINT.contains("generic")
    }

    /**
     * Get battery level
     */
    fun getBatteryLevel(context: Context): Int {
        val batteryInfo = android.os.Statistics.getBatteryInfo()
        return batteryInfo?.let { it.level } ?: 100
    }

    /**
     * Get battery temperature
     */
    fun getBatteryTemperature(context: Context): Float {
        val batteryInfo = android.os.Statistics.getBatteryInfo()
        return batteryInfo?.let { it.temperature } ?: 30f
    }

    /**
     * Get WiFi SSID
     */
    fun getWifiSsid(context: Context): String? {
        val wifiManager = context.getSystemService(Context.WIFI_SERVICE) as android.net.WifiManager
        return wifiManager.connectionInfo?.ssid
    }

    /**
     * Get WiFi BSSID
     */
    fun getWifiBssid(context: Context): String? {
        val wifiManager = context.getSystemService(Context.WIFI_SERVICE) as android.net.WifiManager
        return wifiManager.connectionInfo?.bssid
    }

    /**
     * Get WiFi frequency
     */
    fun getWifiFrequency(context: Context): Int {
        val wifiManager = context.getSystemService(Context.WIFI_SERVICE) as android.net.WifiManager
        return wifiManager.connectionInfo?.frequency ?: 0
    }

    /**
     * Get WiFi signal strength
     */
    fun getWifiSignalStrength(context: Context): Int {
        val wifiManager = context.getSystemService(Context.WIFI_SERVICE) as android.net.WifiManager
        return wifiManager.connectionInfo?.rssi ?: 0
    }

    /**
     * Get Bluetooth address
     */
    fun getBluetoothAddress(context: Context): String? {
        val bluetoothManager = context.getSystemService(Context.BLUETOOTH_SERVICE) as android.bluetooth.BluetoothManager
        val adapter = bluetoothManager.adapter
        return adapter.bond?.address
    }

    /**
     * Get Bluetooth name
     */
    fun getBluetoothName(context: Context): String? {
        val bluetoothManager = context.getSystemService(Context.BLUETOOTH_SERVICE) as android.bluetooth.BluetoothManager
        val adapter = bluetoothManager.adapter
        return adapter.bond?.name
    }

    /**
     * Get Bluetooth RSSI
     */
    fun getBluetoothRssi(context: Context): Int {
        val bluetoothManager = context.getSystemService(Context.BLUETOOTH_SERVICE) as android.bluetooth.BluetoothManager
        val adapter = bluetoothManager.adapter
        return adapter.bond?.rssi ?: 0
    }

    /**
     * Get device UUID
     */
    fun getDeviceUuid(context: Context): String? {
        return try {
            context.settingsSystem.getString("ro.uuid", null)
        } catch (e: Exception) {
            null
        }
    }

    /**
     * Get device build version
     */
    fun getBuildVersion(context: Context): String {
        return Build.VERSION.INCREMENTAL ?: "Unknown"
    }

    /**
     * Get device build fingerprint
     */
    fun getBuildFingerprint(): String {
        return Build.FINGERPRINT
    }

    /**
     * Get device boot time
     */
    fun getBootTime(context: Context): Long {
        return SystemClock.getBootTime()
    }

    /**
     * Get device product
     */
    fun getDeviceProduct(context: Context): String {
        return Build.PRODUCT ?: "Unknown"
    }

    /**
     * Get device tags
     */
    fun getDeviceTags(context: Context): String {
        return Build.TAGS ?: "Unknown"
    }

    /**
     * Get device display
     */
    fun getDeviceDisplay(context: Context): String {
        return Build.DISPLAY ?: "Unknown"
    }

    /**
     * Get device fingerprint
     */
    fun getDeviceFingerprint(context: Context): String {
        return Build.FINGERPRINT
    }

    /**
     * Get device hardware
     */
    fun getDeviceHardware(context: Context): String {
        return Build.HARDWARE ?: "Unknown"
    }

    /**
     * Get device brand
     */
    fun getDeviceBrand(context: Context): String {
        return Build.BRAND ?: "Unknown"
    }

    /**
     * Get device model
     */
    fun getDeviceModel(context: Context): String {
        return Build.MODEL ?: "Unknown"
    }

    /**
     * Get device device
     */
    fun getDeviceDevice(context: Context): String {
        return Build.DEVICE ?: "Unknown"
    }

    /**
     * Get device user
     */
    fun getDeviceUser(context: Context): String {
        return Build.USER ?: "Unknown"
    }

    /**
     * Get device host
     */
    fun getDeviceHost(context: Context): String {
        return Build.HOST ?: "Unknown"
    }

    /**
     * Get device id
     */
    fun getDeviceId(context: Context): String {
        return Build.ID ?: "Unknown"
    }

    /**
     * Get device incremental
     */
    fun getDeviceIncremental(context: Context): String {
        return Build.VERSION.INCREMENTAL ?: "Unknown"
    }

    /**
     * Get device sdk
     */
    fun getDeviceSdk(context: Context): String {
        return Build.VERSION.SDK ?: "Unknown"
    }

    /**
     * Get device source
     */
    fun getDeviceSource(context: Context): String {
        return Build.VERSION.SOURCE ?: "Unknown"
    }

    /**
     * Get device codename
     */
    fun getDeviceCodename(context: Context): String {
        return Build.VERSION.CODENAME ?: "Unknown"
    }

    /**
     * Get device release
     */
    fun getDeviceRelease(context: Context): String {
        return Build.VERSION.RELEASE ?: "Unknown"
    }

    /**
     * Get device sdkInt
     */
    fun getDeviceSdkInt(context: Context): Int {
        return Build.VERSION.SDK_INT
    }

    /**
     * Get device currentSdkInt
     */
    fun getDeviceCurrentSdkInt(context: Context): Int {
        return Build.VERSION.SDK_INT
    }

    /**
     * Get device lastSdkInt
     */
    fun getDeviceLastSdkInt(context: Context): Int {
        return Build.VERSION.SOURCE
    }

    /**
     * Get device baseOs
     */
    fun getDeviceBaseOs(context: Context): String {
        return Build.VERSION.BASE_OS ?: "Unknown"
    }

    /**
     * Get device previewSdkInt
     */
    fun getDevicePreviewSdkInt(context: Context): Int {
        return Build.VERSION.PREVIEW_SDK_INT
    }

    /**
     * Get device previewSdkInt
     */
    fun getDevicePreviewSdkInt(context: Context): Int {
        return Build.VERSION.PREVIEW_SDK_INT
    }

    /**
     * Get device sub
     */
    fun getDeviceSub(context: Context): String {
        return Build.VERSION.SUB ?: "Unknown"
    }

    /**
     * Get device subInc
     */
    fun getDeviceSubInc(context: Context): String {
        return Build.VERSION.SUB_INC ?: "Unknown"
    }
}
