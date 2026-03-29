# connector.py — Handles connecting to the Android device and launching the app.

import subprocess
import time
import uiautomator2 as u2
from config import DEVICE_ID, APP_PACKAGE, LAUNCH_WAIT


class DeviceConnector:
    def __init__(self):
        self.device = None
        self.serial = None

    def connect(self):
        """Find a connected device and connect to it via uiautomator2."""
        print("[Connector] Scanning for connected devices...")

        result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
        lines = result.stdout.strip().split("\n")[1:]
        devices = [
            line.split("\t")[0]
            for line in lines
            if "\tdevice" in line and "offline" not in line
        ]

        if not devices:
            raise RuntimeError(
                "No Android device found. Make sure ADB is connected and the device is unlocked."
            )

        self.serial = DEVICE_ID if DEVICE_ID else devices[0]
        print(f"[Connector] Connecting to: {self.serial}")

        self.device = u2.connect(self.serial)
        self.device.implicitly_wait(10)

        info = self.device.info
        print(f"[Connector] Connected — {info.get('productName', 'Device')} "
              f"({info.get('displayWidth')}x{info.get('displayHeight')})")
        return self.device

    def launch_app(self):
        """Stop and relaunch the app fresh."""
        print(f"[Connector] Launching {APP_PACKAGE}...")
        self.device.app_stop(APP_PACKAGE)
        time.sleep(1)
        self.device.app_start(APP_PACKAGE)
        time.sleep(LAUNCH_WAIT)
        print("[Connector] App is running.")

    def get_current_activity(self):
        """Return the name of the screen currently on display."""
        try:
            info = self.device.app_current()
            activity = info.get("activity", "Unknown")
            # Strip leading dot if present (relative activity name)
            if activity.startswith("."):
                activity = APP_PACKAGE + activity
            return activity
        except Exception:
            return "UnknownActivity"

    def press_back(self):
        self.device.press("back")

    def press_home(self):
        self.device.press("home")
