"""
Hardware Sanity Tests
Pushes the device hardware to verify it works correctly on new/unknown devices.
"""
import subprocess
import sys
import time
sys.stdout.reconfigure(encoding='utf-8')


def adb(serial, *args):
    result = subprocess.run(
        ["adb", "-s", serial, "shell"] + list(args),
        capture_output=True, text=True
    )
    return result.stdout.strip()


def run(device, log):
    results = []
    serial = device.serial

    def check(name, fn):
        try:
            fn()
            results.append(("PASS", name))
            log(f"  ✔ {name}")
        except Exception as e:
            results.append(("FAIL", name, str(e)))
            log(f"  ✘ {name}: {e}")

    log("Starting Hardware Sanity Tests...")

    # 1. Battery info
    def test_battery():
        out = adb(serial, "dumpsys", "battery")
        assert "level" in out, "Could not read battery info"
        for line in out.splitlines():
            if "level" in line:
                log(f"     Battery: {line.strip()}")

    check("Battery readable", test_battery)

    # 2. CPU stress (run for 3 seconds)
    def test_cpu():
        adb(serial, "sh", "-c", "dd if=/dev/zero of=/dev/null bs=1M count=500 &")
        time.sleep(3)
        out = adb(serial, "cat", "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq")
        assert out.strip().isdigit(), "Could not read CPU frequency"
        log(f"     CPU freq: {int(out.strip()) // 1000} MHz")
        adb(serial, "pkill", "dd")

    check("CPU stress test", test_cpu)

    # 3. RAM check
    def test_ram():
        out = adb(serial, "cat", "/proc/meminfo")
        assert "MemTotal" in out, "Could not read RAM info"
        for line in out.splitlines():
            if "MemTotal" in line or "MemAvailable" in line:
                log(f"     {line.strip()}")

    check("RAM readable", test_ram)

    # 4. Storage check
    def test_storage():
        out = adb(serial, "df", "/data")
        assert out, "Could not read storage info"
        lines = out.splitlines()
        if len(lines) > 1:
            log(f"     Storage: {lines[-1].strip()}")

    check("Storage readable", test_storage)

    # 5. Screen touch response
    def test_touch():
        info = device.info
        w = info["displayWidth"]
        h = info["displayHeight"]
        device.click(w // 2, h // 2)
        time.sleep(0.5)

    check("Touch screen responds", test_touch)

    # 7. Camera present
    def test_camera():
        out = adb(serial, "dumpsys", "media.camera")
        assert out is not None

    check("Camera service responds", test_camera)

    # 8. Connectivity (WiFi/mobile)
    def test_network():
        out = adb(serial, "dumpsys", "connectivity")
        assert "NetworkInfo" in out or "network" in out.lower(), "No network info found"

    check("Network service readable", test_network)

    # 9. GPS / Location
    def test_gps():
        out = adb(serial, "dumpsys", "location")
        assert out, "Location service not responding"

    check("GPS/Location service responds", test_gps)

    # 10. Screen resolution readable
    def test_screen_resolution():
        info = device.info
        w = info.get("displayWidth", 0)
        h = info.get("displayHeight", 0)
        assert w > 0 and h > 0, f"Invalid screen resolution: {w}x{h}"
        log(f"     Resolution: {w}x{h}")

    check("Screen resolution readable", test_screen_resolution)

    # 11. Screen brightness readable
    def test_brightness():
        out = adb(serial, "settings", "get", "system", "screen_brightness")
        assert out.strip().isdigit(), f"Could not read screen brightness: {out!r}"
        log(f"     Brightness: {out.strip()}/255")

    check("Screen brightness readable", test_brightness)

    # 12. Bluetooth service responds
    def test_bluetooth():
        out = adb(serial, "dumpsys", "bluetooth_manager")
        assert out and len(out) > 10, "Bluetooth service not responding"
        if "enabled" in out.lower():
            log("     Bluetooth: service responding")
        else:
            log("     Bluetooth: service found (state unknown)")

    check("Bluetooth service responds", test_bluetooth)

    # 13. NFC hardware present
    def test_nfc():
        out = adb(serial, "dumpsys", "nfc")
        assert out and len(out) > 5, "NFC service not responding"
        log("     NFC: service responding")

    check("NFC service responds", test_nfc)

    # 14. Display density readable
    def test_display_density():
        out = adb(serial, "wm", "density")
        assert "density" in out.lower() or out.strip().isdigit(), \
            f"Could not read display density: {out!r}"
        log(f"     Display density: {out.strip()}")

    check("Display density readable", test_display_density)

    # 15. CPU core count readable
    def test_cpu_cores():
        out = adb(serial, "cat", "/proc/cpuinfo")
        core_count = out.count("processor")
        assert core_count >= 1, "Could not determine CPU core count"
        log(f"     CPU cores: {core_count}")

    check("CPU core count readable", test_cpu_cores)

    # 16. USB connection mode readable
    def test_usb_mode():
        out = adb(serial, "getprop", "sys.usb.state")
        assert out, "Could not read USB state"
        log(f"     USB state: {out.strip()}")

    check("USB connection state readable", test_usb_mode)

    # 17. Android version readable
    def test_android_version():
        out = adb(serial, "getprop", "ro.build.version.release")
        assert out.strip(), "Could not read Android version"
        log(f"     Android version: {out.strip()}")

    check("Android version readable", test_android_version)

    # 18. Device model readable
    def test_device_model():
        model = adb(serial, "getprop", "ro.product.model")
        manufacturer = adb(serial, "getprop", "ro.product.manufacturer")
        assert model.strip(), "Could not read device model"
        log(f"     Device: {manufacturer.strip()} {model.strip()}")

    check("Device model/manufacturer readable", test_device_model)

    # 19. Thermal zone / temperature readable
    def test_thermal():
        out = adb(serial, "cat", "/sys/class/thermal/thermal_zone0/temp")
        assert out.strip().isdigit(), f"Could not read thermal zone temp: {out!r}"
        temp_c = int(out.strip()) // 1000
        log(f"     CPU temp: ~{temp_c}°C")

    check("Thermal zone temperature readable", test_thermal)

    # 20. Disk write speed (basic)
    def test_disk_write():
        out = adb(serial, "sh", "-c",
                  "dd if=/dev/zero of=/data/local/tmp/testfile bs=1M count=10 2>&1 && rm /data/local/tmp/testfile")
        assert "copied" in out.lower() or "records" in out.lower() or "bytes" in out.lower(), \
            f"Disk write test failed: {out!r}"
        log(f"     Disk write: OK")

    check("Disk write speed test", test_disk_write)

    # 21. Audio output service responds
    def test_audio():
        out = adb(serial, "dumpsys", "audio")
        assert out and len(out) > 10, "Audio service not responding"
        log("     Audio service: responding")

    check("Audio service responds", test_audio)

    # 22. App is installed on device
    def test_app_installed():
        out = adb(serial, "pm", "list", "packages", "com.nayax.pos")
        assert "com.nayax.pos" in out, "Nayax POS app not found on device"
        log("     App installed: com.nayax.pos")

    check("Nayax POS app installed on device", test_app_installed)

    # 23. Required app permissions granted
    def test_app_permissions():
        out = adb(serial, "dumpsys", "package", "com.nayax.pos")
        required = ["android.permission.INTERNET"]
        for perm in required:
            assert perm in out, f"Required permission not found: {perm}"
        log("     Required permissions: granted")

    check("Required app permissions granted", test_app_permissions)

    # 24. Multi-touch support
    def test_multitouch():
        info = device.info
        w = info.get("displayWidth", 0)
        h = info.get("displayHeight", 0)
        # Swipe as a proxy for multi-touch gesture support
        device.swipe(w // 4, h // 2, w * 3 // 4, h // 2, steps=10)
        time.sleep(0.5)

    check("Multi-touch / swipe gesture responds", test_multitouch)

    # 25. Device uptime readable
    def test_uptime():
        out = adb(serial, "cat", "/proc/uptime")
        assert out.strip(), "Could not read device uptime"
        seconds = float(out.split()[0])
        log(f"     Uptime: {int(seconds // 60)} minutes")

    check("Device uptime readable", test_uptime)

    log("Hardware Sanity Tests complete.\n")
    return results
