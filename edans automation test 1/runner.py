"""
Edan's Automation Test 1
Entry point — discovers connected devices and runs QA tests.
"""

from device import get_connected_devices, get_device_info


def main():
    print("=" * 50)
    print("   Edan's Automation Test 1")
    print("=" * 50)

    devices = get_connected_devices()

    if not devices:
        print("\nNo ADB devices connected. Please connect a device and try again.")
        return

    print(f"\nFound {len(devices)} device(s):\n")
    for serial in devices:
        info = get_device_info(serial)
        print(f"  [{serial}] {info['manufacturer']} {info['model']} — Android {info['android_version']}")

    print("\nReady for QA tests.")
    print("(Tests will be added here as we build them out)")


if __name__ == "__main__":
    main()
