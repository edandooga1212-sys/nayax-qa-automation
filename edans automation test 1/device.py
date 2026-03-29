import subprocess
import re


def get_connected_devices():
    """Returns a list of connected ADB device serials."""
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    devices = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if line and not line.startswith("List") and "\tdevice" in line:
            serial = line.split("\t")[0]
            devices.append(serial)
    return devices


def get_device_info(serial):
    """Returns basic info about a device."""
    def prop(name):
        r = subprocess.run(
            ["adb", "-s", serial, "shell", "getprop", name],
            capture_output=True, text=True
        )
        return r.stdout.strip()

    return {
        "serial": serial,
        "manufacturer": prop("ro.product.manufacturer"),
        "model": prop("ro.product.model"),
        "android_version": prop("ro.build.version.release"),
        "sdk": prop("ro.build.version.sdk"),
        "build": prop("ro.build.display.id"),
    }


if __name__ == "__main__":
    devices = get_connected_devices()
    if not devices:
        print("No devices connected.")
    else:
        for serial in devices:
            info = get_device_info(serial)
            print(f"\nDevice: {info['serial']}")
            print(f"  Manufacturer : {info['manufacturer']}")
            print(f"  Model        : {info['model']}")
            print(f"  Android      : {info['android_version']} (SDK {info['sdk']})")
            print(f"  Build        : {info['build']}")
