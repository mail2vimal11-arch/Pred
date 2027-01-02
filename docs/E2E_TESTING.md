# End-to-end test status

## Verified (this host)

- Full protocol loop against the **Python reference agent**, launched via a real
  stager link over HTTPS:
  - bootstrap fetch (stager token) -> X25519 ECDH -> AES-256-GCM C2 channel
  - agent registration/heartbeat (appears online in the operator console)
  - task dispatch (`fs.read` of a 600,000-byte file) -> chunked artifact upload
    -> operator download with `X-SHA256` verified equal to the on-disk file hash
- 34/34 pytest green (crypto round-trips, protocol framing, API, stager, SSE).

## Android APK — built, on-device test blocked

The Android agent (`android/`) implements the same protocol in Kotlin and was
built with Gradle 8.0 into a signed debug APK
(`android/app/build/outputs/apk/debug/app-debug.apk`,
`com.rudra.agent`, targetSdk 34). Its crypto core is byte-for-byte
interoperable with the Python reference (8 JVM unit tests cross-check the
exact wire bytes).

On-device execution on this server is currently blocked by the environment:

| Attempt | Result |
|---|---|
| AVD x86_64, API 37, TCG | QEMU process CPU flat after ~0.5 s; guest never reaches `boot_completed`; adb stays `offline` |
| AVD x86_64, API 33, TCG | Identical freeze (rules out image-specific cause) |
| Direct `qemu-system-x86_64-headless` with emulator argv | Access violation (0xC0000005) ~3 s after start |
| AVD arm64-v8a (API 34) | Emulator 37.3.10 QEMU2 rejects: *"Avd's CPU Architecture 'arm64' is not supported by the QEMU2 emulator on x86_64 host"* |

Host context: Windows Server 2025, **nested VM** (hypervisor detected), no
usable HW acceleration, host `QueryPerformanceCounter` verified drift-free.
Most consistent explanation: TCG on this nested host never delivers the
guest's timer/interrupts once the guest kernel idles (HLT) — a known-fragile
combination.

Unblocking options (need host-level action):

1. `bcdedit /set disabledynamictick yes` + **reboot** the host (changes
   Windows timing behaviour system-wide; the host also runs other services).
2. Run the APK test on a real device or a non-nested VM with HAXM/WHPX.
3. Accept the reference-agent E2E as the verified loop; the APK is built and
   protocol-byte-verified but not yet run on a device.

The device test is one pass once a device is available (provision an agent
and a stager link via the operator API — see `PROTOCOL.md` — then):

```
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell pm grant com.rudra.agent android.permission.ACCESS_FINE_LOCATION \
  android.permission.ACCESS_COARSE_LOCATION android.permission.RECORD_AUDIO \
  android.permission.READ_CONTACTS android.permission.READ_SMS \
  android.permission.POST_NOTIFICATIONS
# In the app: stager URL http://10.0.2.2:18443/dl/<token>,
# C2 override ws://10.0.2.2:18443/c2, tap Connect
```
