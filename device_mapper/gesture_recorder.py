# gesture_recorder.py — Listens to the real touchscreen input from the device.
#
# Runs silently in a background thread while the watcher is active.
# Every time you tap the screen, it records the exact X/Y coordinate and timestamp.
# The watcher then uses this to figure out WHICH button you tapped to reach each screen.
#
# Device: goodix_gt1x-ts touchscreen on /dev/input/event2
# Coordinate range: X 0–720, Y 0–1280 (matches screen pixels exactly, no scaling needed)

import re
import subprocess
import threading
import time


TOUCH_DEVICE = "/dev/input/event2"   # The touchscreen input device on this specific phone


def find_element_at(elements, x, y):
    """
    Given a tap at (x, y) on screen, find which element was tapped.

    Works in two passes:
    1. Find a clickable element whose bounding box actually contains the tap point.
    2. If none found, find the element whose centre is closest to the tap point.
       (Catches cases where the tap is just outside a button's border.)
    """
    # Pass 1 — look for a clickable element that contains the tap point
    for e in elements:
        b = e.get("bounds", {})
        if (b.get("left", 0) <= x <= b.get("right", 0) and
                b.get("top", 0) <= y <= b.get("bottom", 0) and
                e.get("clickable")):
            return e

    # Pass 2 — any element (even non-clickable) that contains the point
    for e in elements:
        b = e.get("bounds", {})
        if (b.get("left", 0) <= x <= b.get("right", 0) and
                b.get("top", 0) <= y <= b.get("bottom", 0)):
            return e

    # Pass 3 — closest element by distance from its centre
    if elements:
        return min(
            elements,
            key=lambda e: (
                abs(e["bounds"].get("center_x", 0) - x) +
                abs(e["bounds"].get("center_y", 0) - y)
            )
        )

    return None


def nice_label(element):
    """Return the most human-readable name for an element."""
    return (
        element.get("text", "").strip() or
        element.get("content_desc", "").strip() or
        element.get("resource_id", "").split("/")[-1] or
        "unnamed"
    )


class GestureRecorder:
    """
    Listens to raw touch events from the Android device in a background thread.

    Each time the user taps the screen, records:
        { "time": <unix timestamp>, "x": <pixel x>, "y": <pixel y> }

    Call last_tap_before(timestamp) to find out what was tapped just before
    a screen change happened.
    """

    def __init__(self, serial):
        self.serial   = serial
        self.taps     = []        # Running list of all recorded taps
        self._proc    = None
        self._thread  = None
        self._x       = None      # Most recent X position seen in event stream
        self._y       = None      # Most recent Y position seen in event stream
        self._running = False

    # ── Public API ────────────────────────────────────────────────────────────

    def start(self):
        """Start listening to touch events in a background thread."""
        self._running = True
        self._proc = subprocess.Popen(
            ["adb", "-s", self.serial, "shell", "getevent", "-l", TOUCH_DEVICE],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop the background listener."""
        self._running = False
        if self._proc:
            try:
                self._proc.terminate()
            except Exception:
                pass

    def last_tap_before(self, timestamp, window=3.0):
        """
        Find the most recent tap that happened BEFORE `timestamp`
        and no more than `window` seconds before it.

        Returns a tap dict {"time", "x", "y"} or None if nothing found.
        """
        for tap in reversed(self.taps):
            if tap["time"] <= timestamp:
                if (timestamp - tap["time"]) <= window:
                    return tap
                break    # Taps are ordered — no point looking further back
        return None

    # ── Internal thread loop ──────────────────────────────────────────────────

    def _read_loop(self):
        """
        Reads the raw event stream line by line.
        Example lines (with -l flag):
            /dev/input/event2: EV_ABS  ABS_MT_POSITION_X  000002d0
            /dev/input/event2: EV_ABS  ABS_MT_POSITION_Y  00000430
            /dev/input/event2: EV_KEY  BTN_TOUCH          DOWN
            /dev/input/event2: EV_SYN  SYN_REPORT         00000000
        """
        for line in self._proc.stdout:
            if not self._running:
                break
            line = line.strip()

            # Update current X position
            if "ABS_MT_POSITION_X" in line:
                m = re.search(r"([0-9a-f]+)\s*$", line)
                if m:
                    self._x = int(m.group(1), 16)

            # Update current Y position
            elif "ABS_MT_POSITION_Y" in line:
                m = re.search(r"([0-9a-f]+)\s*$", line)
                if m:
                    self._y = int(m.group(1), 16)

            # Finger touches screen → record the tap
            elif "BTN_TOUCH" in line and "DOWN" in line:
                if self._x is not None and self._y is not None:
                    self.taps.append({
                        "time": time.time(),
                        "x":    self._x,
                        "y":    self._y,
                    })
                    # Keep only the last 100 taps to avoid using too much memory
                    if len(self.taps) > 100:
                        self.taps = self.taps[-100:]
