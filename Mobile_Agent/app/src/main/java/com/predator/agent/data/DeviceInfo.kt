package com.predator.agent.data

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.PowerManager
import android.util.Log
import android.view.WindowManager

/**
 * DeviceInfo - Helper class for device information
 */
class DeviceInfo(private val context: Context) {

    companion object {
        private const val TAG = "DeviceInfo"
    }

    fun getDeviceInfo(): DeviceInfo {
        val battery = getBattery()
        val wifi = getWifi()
        val bluetooth = getBluetooth()
        val sensors = getSensors()
        val locale = getLocale()

        return DeviceInfo(
            type = DeviceType.ANDROID,
            name = getDeviceName(),
            model = Build.MODEL ?: "Unknown",
            manufacturer = Build.MANUFACTURER ?: "Unknown",
            product = Build.PRODUCT ?: "Unknown",
            bootTime = SystemClock.getBootTime(),
            battery = battery,
            wifi = wifi,
            bluetooth = bluetooth,
            sensors = sensors,
            locale = locale,
            imei = getImei(),
            androidId = getAndroidId(),
            serialNumber = getSerialNumber(),
            uuid = getUuid(),
            root = checkRoot(),
            emulator = checkEmulator(),
            secureBoot = checkSecureBoot(),
            encrypted = checkEncrypted(),
            lastSeen = System.currentTimeMillis(),
            status = DeviceStatus.ACTIVE,
            appVersion = getBuildVersion(),
            appPackage = context.packageName
        )
    }

    private fun getDeviceName(): String {
        return if (Build.MODEL?.contains("Build") == true) {
            Build.MODEL.substringAfter("Build").trim()
        } else {
            Build.MODEL ?: "Unknown"
        }
    }

    private fun getBattery(): DeviceInfo.Battery {
        val batteryInfo = android.os.Statistics.getBatteryInfo()
        val batteryLevel = batteryInfo?.let { it.level } ?: 100

        return DeviceInfo.Battery(
            level = batteryLevel,
            temperature = batteryInfo?.let { it.temperature } ?: 30f,
            voltage = batteryInfo?.let { it.voltage } ?: 3700,
            present = batteryInfo?.let { it.present } ?: true
        )
    }

    private fun getWifi(): DeviceInfo.Wifi {
        val wifiInfo = WifiManager().let {
            try {
                it.connectionInfo
            } catch (e: Exception) {
                null
            }
        }

        return DeviceInfo.Wifi(
            level = wifiInfo?.let { it.rssi } ?: 0,
            ssid = wifiInfo?.let { it.ssid },
            bssid = wifiInfo?.let { it.bssid },
            frequency = wifiInfo?.let { it.frequency } ?: 0,
            signalStrength = wifiInfo?.let { it.level } ?: 0
        )
    }

    private fun getBluetooth(): DeviceInfo.Bluetooth {
        val bluetoothManager = context.getSystemService(Context.BLUETOOTH_SERVICE) as android.bluetooth.BluetoothManager
        val adapter = bluetoothManager.adapter
        val bond = adapter.bond

        return DeviceInfo.Bluetooth(
            level = bond?.let { it.level } ?: 0,
            address = bond?.let { it.address },
            name = bond?.let { it.name },
            rssi = bond?.let { it.rssi } ?: 0
        )
    }

    private fun getSensors(): DeviceInfo.Sensors {
        return DeviceInfo.Sensors(
            accelerometer = Build.FINGERPRINT.contains("accelerometer"),
            gyroscope = Build.FINGERPRINT.contains("gyroscope"),
            magnetometer = Build.FINGERPRINT.contains("magnetometer"),
            proximity = Build.FINGERPRINT.contains("proximity"),
            orientation = Build.FINGERPRINT.contains("orientation")
        )
    }

    private fun getLocale(): DeviceInfo.Locale {
        val locale = Locale.getDefault()
        return DeviceInfo.Locale(
            language = locale.language,
            country = locale.country,
            variant = locale.variant
        )
    }

    private fun getImei(): String? {
        return try {
            android.telephony.TelephonyManager().let {
                it.imei
            }
        } catch (e: Exception) {
            null
        }
    }

    private fun getAndroidId(): String? {
        return try {
            context.settingsSystem.getString("android_id", null)
        } catch (e: Exception) {
            null
        }
    }

    private fun getSerialNumber(): String? {
        return try {
            context.settingsSystem.getString("ro.serialno", null)
        } catch (e: Exception) {
            null
        }
    }

    private fun getUuid(): String? {
        return try {
            context.settingsSystem.getString("ro.uuid", null)
        } catch (e: Exception) {
            null
        }
    }

    private fun checkRoot(): Boolean {
        return try {
            val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
            pm.isInteractive && !pm.isLowMemory
            pm.isInteractive && !pm.isLowMemory
        } catch (e: Exception) {
            false
        }
    }

    private fun checkEmulator(): Boolean {
        return Build.FINGERPRINT.contains("generic") ||
                Build.MODEL.contains("google") ||
                Build.MODEL.contains("emulator") ||
                Build.HOST.contains("emulator") ||
                Build.FINGERPRINT.split(":").firstOrNull()?.contains("generic") == true
    }

    private fun checkSecureBoot(): Boolean {
        return Build.IS_DEBUGGABLE || Build.IS_USER_DEBUGGING
    }

    private fun checkEncrypted(): Boolean {
        return Build.IS_DEBUGGABLE || Build.IS_USER_DEBUGGING
    }

    private fun getBuildVersion(): String {
        return Build.VERSION.INCREMENTAL ?: "Unknown"
    }
}
