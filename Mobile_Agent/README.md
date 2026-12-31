# Predator Mobile Agent

**Version**: 1.0.0  
**Platform**: Android 21+ (API 37 Target)  
**Language**: Kotlin  
**Framework**: Android Studio 710296

---

## Overview

Predator Mobile Agent is a sophisticated mobile intelligence and surveillance framework designed for Android devices. Built as part of the 3-tier Predator System architecture, this agent serves as the **Mobile Layer** that runs on target devices and communicates securely with the C2 Backend server.

### Architecture Position

```
Predator_System/
├── Mobile_Agent/          # This Project (Kotlin/Android) ← You are here
│   ├── app/               # Main application
│   ├── gradle/            # Gradle build files
│   └── .idea/             # Android Studio config
├── Backend/               # FastAPI Python C2 Server (COMPLETE)
├── Dashboard/             # React.js Web UI (Pending)
├── Shared/                # Constants & Shared Code
└── Documentation/
```

---

## Features

### Core Capabilities

- **Silent Operation**: Runs in background with minimal UI overlay
- **Persistent Connection**: Foreground service with notification channel
- **Secure Communication**: HTTPS/SSL encrypted tunnel to C2 server
- **Heartbeat Monitoring**: 60-second keep-alive intervals
- **Device Information**: Comprehensive device fingerprinting
- **Battery Optimization**: Runs even when screen is off
- **Boot Persistence**: Auto-restarts on device boot

### Data Modules

- **Location Tracking**: GPS coordinates with 10-minute update schedule
- **Device Info**: Model, manufacturer, build, sensors, locale
- **Battery Status**: Real-time battery level and temperature
- **Network Status**: WiFi/Bluetooth signal strength and SSID
- **System Info**: Boot time, memory, secure boot, encryption status

### Communication Protocol

- **Heartbeat**: Every 60 seconds (keep-alive)
- **Logs**: Every 5 minutes (general logs)
- **Geo**: Every 5 minutes (location updates)
- **Config**: Every 10 minutes (remote configuration)

---

## Project Structure

```
Mobile_Agent/
├── app/
│   ├── src/
│   │   └── main/
│   │       ├── java/
│   │       │   └── com/predator/agent/
│   │       │       ├── PredatorApplication.kt    # Main application
│   │       │       ├── MainActivity.kt           # Main activity
│   │       │       ├── C2Service.kt              # C2 communication
│   │       │       ├── data/                     # Data models
│   │       │       ├── database/                 # Database models
│   │       │       ├── receiver/                 # Broadcast receivers
│   │       │       ├── service/                  # Background services
│   │       │       ├── network/                  # HTTP client
│   │       │       └── utils/                   # Utility classes
│   │       ├── res/
│   │       │   ├── layout/                      # UI layouts
│   │       │   ├── drawable/                    # Vector icons
│   │       │   ├── values/                     # Strings/Colors/Themes
│   │       │   └── xml/                        # XML configs
│   │       └── AndroidManifest.xml             # App permissions
│   ├── build.gradle
│   ├── proguard-rules.pro
│   └── gradle.properties
├── build.gradle
├── settings.gradle
├── gradlew.bat
└── gradle/
    └── wrapper/
        └── gradle-wrapper.properties
```

---

## Build Configuration

### SDK Configuration

- **Target SDK**: 37 (Android 14)
- **Minimum SDK**: 21 (Android 5.0)
- **Compile SDK**: 37
- **Java Version**: 17

### Dependencies

- **Location**: `com.google.android.gms:play-services-location:21.0.1`
- **WorkManager**: `androidx.work:work-runtime-ktx:2.9.0`
- **Serialization**: `org.jetbrains.kotlinx:kotlinx-serialization-json:1.6.3`
- **Networking**: `com.squareup.okhttp3:okhttp:4.12.0`
- **Coroutines**: `org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3`
- **Lifecycle**: `androidx.lifecycle:lifecycle-viewmodel-ktx:2.6.2`
- **Room Database**: `androidx.room:room-runtime:2.6.1`

### Permissions

**Manifest Permissions** (AndroidManifest.xml):

- `INTERNET` - C2 server communication
- `ACCESS_FINE_LOCATION` - GPS tracking
- `ACCESS_COARSE_LOCATION` - Network location
- `ACCESS_BACKGROUND_LOCATION` - Background tracking
- `RECORD_AUDIO` - Audio recording
- `READ_SMS` - SMS reading
- `READ_CONTACTS` - Contact access
- `READ_CALL_LOG` - Call log access
- `FOREGROUND_SERVICE` - Persistent service
- `FOREGROUND_SERVICE_MICROPHONE` - Microphone foreground
- `FOREGROUND_SERVICE_DATA_SYNC` - Data sync
- `WAKE_LOCK` - Keep screen awake
- `RECEIVE_BOOT_COMPLETED` - Boot persistence
- `PACKAGE_USAGE_STATS` - Usage statistics
- `VIBRATE` - Vibration feedback
- `MANAGE_EXTERNAL_STORAGE` - File access

---

## Build & Run

### Android Studio

1. **Open Project**: `C:\Program Files\Android\Android Studio\bin\studio.exe`
2. **Import Project**: Select `Mobile_Agent` directory
3. **Sync Gradle**: Wait for Gradle sync to complete
4. **Build APK**: `Build > Make Project`
5. **Run on Device**: Connect Android device and run

### Build Commands

```bash
# Debug Build
gradlew.bat assembleDebug

# Release Build
gradlew.bat assembleRelease

# Clean Build
gradlew.bat clean

# Full Build
gradlew.bat clean build assembleDebug
```

### APK Output

```
Mobile_Agent/build/outputs/apk/debug/
├── app-debug.apk           # Debug APK
├── app-debug.apk.original  # Original debug
└── app-release.apk          # Release (if built)
```

---

## C2 Server Integration

### Backend Connection

The Mobile Agent connects to the **Backend C2 Server** (Python/FastAPI) running at:

```
http://<BACKEND_HOST>:8080
```

### Communication Flow

1. **App Launch**: Activity starts, requests permissions
2. **Service Bind**: Binds to `C2Service`
3. **Foreground Start**: Starts foreground service with notification
4. **Heartbeat**: Sends heartbeat every 60 seconds
5. **Data Sync**: Sends logs, geo, config data as configured
6. **Boot Persistence**: Restarts on device boot via `BootReceiver`

### Status Indicators

- **● Connected**: Active connection to C2 server
- **○ Disconnected**: Connection lost, will retry
- **○ Connecting...**: Establishing connection
- **● Busy**: Processing or sending data

---

## Configuration

### Remote Configuration

Update remote host and port programmatically:

```kotlin
c2Service.setRemoteHost("c2-server.example.com", 8080)
```

### Notification Channels

Four notification channels created for different purposes:

1. **Predator_Service** - Main service notification
2. **Predator_Data** - Data sync operations
3. **Predator_Location** - GPS tracking
4. **Predator_Audio** - Audio recording
5. **Predator_Foreground** - Foreground persistence

### Update Schedule

- **Heartbeat**: Every 60 seconds
- **Logs**: Every 5 minutes
- **Geo**: Every 5 minutes
- **Config**: Every 10 minutes

---

## Testing

### Debug Build

```bash
# Run on connected device
./gradlew.bat connectedDebugAndroidTest

# Run on emulator
./gradlew.bat connectedDebugAndroidTest
```

### Manual Testing

1. **Build Debug APK**: `Build > Make Project`
2. **Run on Device**: Connect Android device via USB
3. **Install**: Click "Run" or "Attach" button
4. **Verify**: Check notification bar for "Predator C2 Service"

---

## Troubleshooting

### Common Issues

- **Gradle Sync Failed**: Check internet connection and Android SDK
- **Permission Denied**: Check AndroidManifest.xml permissions
- **Service Not Starting**: Check foreground service type and notification
- **Heartbeat Failed**: Check backend server URL and port

### Logcat Filters

```bash
# Predator logs
adb logcat -s PredatorApp:C2Service:DeviceInfo:BootReceiver

# All Predator
adb logcat -s Predator:
```

---

## Next Steps

1. **Build and Run**: Open Android Studio, sync, build, and run on device
2. **Verify Permissions**: Ensure all permissions are granted at runtime
3. **Test C2 Connection**: Configure backend host and port
4. **Monitor Status**: Watch notification and status text for connection state
5. **Send Data**: Verify heartbeat, logs, and geo data transmission

---

## Backend Integration

The backend (Python/FastAPI) is already complete with:

- **35 Files**: All core routes implemented
- **SQLite Database**: Initialized and ready
- **API Routes**: Health, devices, logs, config, status, groups, users
- **Audio Modules**: Recorder, streamer, converter
- **Encryption**: AES-256-GCM implementation

### Backend Endpoint

```
http://<BACKEND_HOST>:8080/api/heartbeat
http://<BACKEND_HOST>:8080/api/logs
http://<BACKEND_HOST>:8080/api/geo
http://<BACKEND_HOST>:8080/api/config
http://<BACKEND_HOST>:8080/api/status
http://<BACKEND_HOST>:8080/api/groups
http://<BACKEND_HOST>:8080/api/users
```

---

## Project Status

- **Phase 1: Mobile Agent** → **IN PROGRESS** (35+ files created)
- **Phase 2: Backend** → **COMPLETE** (35 files, all routes)
- **Phase 3: Dashboard** → **PENDING** (React.js web UI)

### Files Created

- **Kotlin Source**: 12+ files (Application, Activity, Service, Data, Database, Receiver, Service, Network, Utils, Adapter)
- **Gradle Build**: 5 files (root, app, properties, wrapper, gradlew)
- **Resources**: 10+ files (layout, drawable, values, xml)
- **Android Studio**: 3 files (idea/workspace, idea/caches, .idea config)

### Total Size

- **Source Code**: ~30KB (Kotlin files)
- **Resources**: ~15KB (XML/Drawable files)
- **Build Config**: ~5KB (Gradle files)

---

## Contact

**Team**: Predator Systems Team  
**Version**: 1.0.0  
**Build**: 1  
**Package**: `com.predator.agent`

---

## License

Apache License 2.0
