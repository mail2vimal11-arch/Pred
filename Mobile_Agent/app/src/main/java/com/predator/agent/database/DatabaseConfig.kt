package com.predator.agent.database

import android.content.Context
import androidx.room.*
import com.predator.agent.data.DeviceStatus
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.Serializable
import java.util.Date

/**
 * DatabaseConfig - Room database configuration
 */
@Database(
    entities = [DeviceInfoEntity::class],
    version = 1,
    exportSchema = true
)
@TypeConverters(DeviceTypeConverter::class, DeviceStatusConverter::class)
abstract class DatabaseConfig : RoomDatabase() {

    abstract fun getDeviceDao(): DeviceDao

    companion object {
        @Volatile
        private var INSTANCE: DatabaseConfig? = null

        fun getDatabase(context: Context): DatabaseConfig {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    DatabaseConfig::class.java,
                    "predator.db"
                )
                    .addCallback(object : Callback() {
                        override fun onOpen(db: SupportSQLiteDatabase) {
                            val instance = INSTANCE
                            if (instance != null) {
                                return@Callback
                            }
                            INSTANCE = instance
                        }
                    })
                    .build()
                INSTANCE = instance
                instance
            }
        }
    }
}

/**
 * DeviceInfoEntity - Device information entity
 */
@Entity(tableName = "devices")
@TypeConverters(DeviceTypeConverter::class, DeviceStatusConverter::class)
@DataClass
data class DeviceInfoEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val type: DeviceType,
    val name: String,
    val model: String,
    val manufacturer: String,
    val product: String,
    val bootTime: Long,
    val battery: Battery,
    val wifi: Wifi,
    val bluetooth: Bluetooth,
    val sensors: Sensors,
    val locale: Locale,
    val imei: String?,
    val androidId: String?,
    val serialNumber: String?,
    val uuid: String?,
    val root: Boolean,
    val emulator: Boolean,
    val secureBoot: Boolean,
    val encrypted: Boolean,
    val lastSeen: Long,
    val status: DeviceStatus,
    val appVersion: String,
    val appPackage: String
)

/**
 * Battery - Battery information entity
 */
@TypeConverter
fun asString(value: DeviceInfo.Battery): String {
    return json.encodeToString(DeviceInfo.Battery.serializer(), value)
}

@TypeConverter
fun fromString(value: String): DeviceInfo.Battery {
    return json.decodeFromString(DeviceInfo.Battery.serializer(), value)
}

/**
 * Wifi - WiFi information entity
 */
@TypeConverter
fun asString(value: DeviceInfo.Wifi): String {
    return json.encodeToString(DeviceInfo.Wifi.serializer(), value)
}

@TypeConverter
fun fromString(value: String): DeviceInfo.Wifi {
    return json.decodeFromString(DeviceInfo.Wifi.serializer(), value)
}

/**
 * Bluetooth - Bluetooth information entity
 */
@TypeConverter
fun asString(value: DeviceInfo.Bluetooth): String {
    return json.encodeToString(DeviceInfo.Bluetooth.serializer(), value)
}

@TypeConverter
fun fromString(value: String): DeviceInfo.Bluetooth {
    return json.decodeFromString(DeviceInfo.Bluetooth.serializer(), value)
}

/**
 * Sensors - Sensors information entity
 */
@TypeConverter
fun asString(value: DeviceInfo.Sensors): String {
    return json.encodeToString(DeviceInfo.Sensors.serializer(), value)
}

@TypeConverter
fun fromString(value: String): DeviceInfo.Sensors {
    return json.decodeFromString(DeviceInfo.Sensors.serializer(), value)
}

/**
 * Locale - Locale information entity
 */
@TypeConverter
fun asString(value: DeviceInfo.Locale): String {
    return json.encodeToString(DeviceInfo.Locale.serializer(), value)
}

@TypeConverter
fun fromString(value: String): DeviceInfo.Locale {
    return json.decodeFromString(DeviceInfo.Locale.serializer(), value)
}

/**
 * DeviceDao - Device information DAO
 */
@Dao
abstract class DeviceDao {

    @Query("SELECT * FROM devices ORDER BY lastSeen DESC")
    abstract fun getAllDevices(): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE id = :id")
    abstract fun getDeviceById(id: Long): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE type = :type")
    abstract fun getDevicesByType(type: DeviceType): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE status = :status")
    abstract fun getDevicesByStatus(status: DeviceStatus): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE name = :name")
    abstract fun getDeviceByName(name: String): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE model = :model")
    abstract fun getDeviceByModel(model: String): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE manufacturer = :manufacturer")
    abstract fun getDeviceByManufacturer(manufacturer: String): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE imei = :imei")
    abstract fun getDeviceByImei(imei: String): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE androidId = :androidId")
    abstract fun getDeviceByAndroidId(androidId: String): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE root = 1")
    abstract fun getRootDevices(): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE emulator = 1")
    abstract fun getEmulatorDevices(): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE secureBoot = 0")
    abstract fun getNonSecureBootDevices(): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE encrypted = 0")
    abstract fun getNonEncryptedDevices(): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices ORDER BY lastSeen DESC LIMIT 10")
    abstract fun getRecentDevices(limit: Int = 10): Flow<List<DeviceInfoEntity>>

    @Query("SELECT * FROM devices WHERE lastSeen > :timestamp ORDER BY lastSeen DESC")
    abstract fun getDevicesAfterTimestamp(timestamp: Long): Flow<List<DeviceInfoEntity>>

    @Query("UPDATE devices SET lastSeen = :lastSeen WHERE id = :id")
    abstract fun updateLastSeen(id: Long, lastSeen: Long)

    @Query("UPDATE devices SET status = :status WHERE id = :id")
    abstract fun updateStatus(id: Long, status: DeviceStatus)

    @Query("DELETE FROM devices WHERE id = :id")
    abstract fun deleteDevice(id: Long)

    @Query("DELETE FROM devices")
    abstract fun deleteAllDevices()

    @Transaction
    @Query("SELECT * FROM devices WHERE type = :type AND status = :status ORDER BY lastSeen DESC LIMIT 1")
    abstract fun getLatestDevice(type: DeviceType, status: DeviceStatus): Flow<DeviceInfoEntity?>

    @Query("SELECT * FROM devices WHERE imei = :imei OR androidId = :androidId OR serialNumber = :serialNumber OR uuid = :uuid")
    abstract fun getDeviceByUniqueIdentifier(imei: String?, androidId: String?, serialNumber: String?, uuid: String?): Flow<DeviceInfoEntity?>
}

/**
 * DeviceType - Device type converter
 */
object DeviceTypeConverter {
    @TypeConverter
    fun asString(value: DeviceType): String {
        return value.name
    }

    @TypeConverter
    fun fromString(value: String): DeviceType {
        return DeviceType.valueOf(value)
    }
}

/**
 * DeviceStatus - Device status converter
 */
object DeviceStatusConverter {
    @TypeConverter
    fun asString(value: DeviceStatus): String {
        return value.name
    }

    @TypeConverter
    fun fromString(value: String): DeviceStatus {
        return DeviceStatus.valueOf(value)
    }
}
