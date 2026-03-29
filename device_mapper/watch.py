# watch.py — Passive Screen Watcher
#
# YOU navigate the app. This script silently watches in the background,
# detects every new screen you land on, and records it automatically.
#
# How to use:
#   1. Make sure your device is connected:  adb devices
#   2. Open the app on your device manually.
#   3. Run this script:  python watch.py
#   4. Navigate the app however you like — tap menus, open drawers, go deep.
#   5. Press Ctrl+C when done. Everything is saved automatically.
#
# The output is added to the SAME map.json the rest of the tools use,
# so your inspector and dashboard will show the new screens right away.

import sys
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

import uiautomator2 as u2

from config            import DEVICE_ID, OUTPUT_DIR, SCREENSHOT_DIR, MAP_FILE
from analyzer          import parse_hierarchy
from gesture_recorder  import GestureRecorder, find_element_at, nice_label

NAV_GRAPH_FILE = os.path.join(os.path.dirname(MAP_FILE), "nav_graph.json")


# ── Settings ──────────────────────────────────────────────────────────────────
POLL_INTERVAL = 0.7    # How often (seconds) to check if the screen changed
STABLE_WAIT   = 0.6    # How long to wait after detecting a change before capturing
                        # (gives the screen time to fully load before we read it)

LIVE_SCREEN_PATH = r"C:\Users\Edan\OneDrive\Desktop\Official test\.claude\live_screen.png"


# ── Connect to device ─────────────────────────────────────────────────────────
print()
print("=" * 60)
print("   PASSIVE SCREEN WATCHER  —  You Drive, I Record")
print("=" * 60)
print()

device = u2.connect(DEVICE_ID) if DEVICE_ID else u2.connect()
print(f"✅  Connected to device: {device.serial}")
print()

os.makedirs(OUTPUT_DIR,     exist_ok=True)
os.makedirs(SCREENSHOT_DIR, exist_ok=True)


# ── Load existing map so we don't duplicate already-known screens ──────────────
# Think of this like a notebook we've already filled some pages in.
# We open it, check what we already know, and only write NEW pages.
if os.path.exists(MAP_FILE):
    with open(MAP_FILE, encoding="utf-8") as f:
        existing_data = json.load(f)
    screens = existing_data.get("screens", {})
    # Collect all fingerprint hashes we already know about
    known_hashes = set(
        v.get("fingerprint_hash", "")
        for v in screens.values()
        if v.get("fingerprint_hash")
    )
    print(f"📂  Loaded existing map — {len(screens)} screens already recorded.")
    print(f"    New screens found today will be added on top.\n")
else:
    screens      = {}
    known_hashes = set()
    print("📂  No existing map found — starting fresh.\n")

visit_count  = len(screens)    # Start numbering from where we left off
session_new  = 0               # How many NEW screens found in THIS session
last_hash    = None

# ── Load or create nav graph ──────────────────────────────────────────────────
# The nav graph records: "on screen X, tapping element Y leads to screen Z"
if os.path.exists(NAV_GRAPH_FILE):
    with open(NAV_GRAPH_FILE, encoding="utf-8") as f:
        nav_graph = json.load(f)
else:
    nav_graph = {}

# ── Start gesture recorder ────────────────────────────────────────────────────
recorder = GestureRecorder(device.serial)
recorder.start()
print("🖐  Gesture recorder started — your taps are now being tracked.\n")

# Track the previous screen so we can record transitions
prev_screen_name = None
prev_elements    = []


# ── Helper: get a unique fingerprint for the current screen ───────────────────
def get_screen_state():
    """
    Checks what is currently on the device screen.
    Returns a fingerprint (unique ID for this screen), the activity name,
    and the raw XML layout data.

    The fingerprint is built from the list of all element resource-IDs visible
    on screen. Two screens are considered 'the same' if they have the exact
    same set of element IDs — even if the text content differs (e.g. a list
    showing different items still has the same element IDs).
    """
    try:
        # Ask the device what app/screen is currently active
        info     = device.app_current()
        activity = info.get("activity", "UnknownActivity")
        package  = info.get("package",  "")
        if activity.startswith("."):         # Relative activity name → make absolute
            activity = package + activity

        # Get the full UI layout as XML
        xml = device.dump_hierarchy(compressed=True)

        # Extract all resource IDs from the XML and sort them
        root = ET.fromstring(xml)
        ids  = sorted(set(
            n.attrib.get("resource-id", "")
            for n in root.iter("node")
            if n.attrib.get("resource-id", "")
        ))

        # Hash the IDs into a short fingerprint
        fp       = hashlib.md5("|".join(ids).encode()).hexdigest()[:16]
        sig_hash = hashlib.md5(f"{activity}|{fp}".encode()).hexdigest()[:16]

        return sig_hash, activity, xml

    except Exception:
        return None, None, None


# ── Helper: save map.json (atomic write — prevents corrupt reads) ──────────────
# Instead of writing directly to map.json (which can be half-written when
# build_inspector.py tries to read it), we write to a temp file first,
# then instantly swap it in. The swap is near-instant, so the file is
# never in a broken state.
def save_map():
    dir_name = os.path.dirname(os.path.abspath(MAP_FILE))
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"screens": screens}, f, indent=2, ensure_ascii=False)
        shutil.move(tmp_path, MAP_FILE)
    except Exception:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ── Helper: save nav_graph.json (atomic) ──────────────────────────────────────
def save_nav_graph(nav_graph):
    dir_name = os.path.dirname(os.path.abspath(NAV_GRAPH_FILE))
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(nav_graph, f, indent=2, ensure_ascii=False)
        shutil.move(tmp_path, NAV_GRAPH_FILE)
    except Exception:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ── Helper: rebuild the live inspector HTML ───────────────────────────────────
def rebuild_inspector():
    """Re-runs build_inspector.py so the browser shows the updated screen list."""
    try:
        script = os.path.join(
            r"C:\Users\Edan\OneDrive\Desktop\Official test\.claude",
            "build_inspector.py"
        )
        subprocess.run([sys.executable, script], timeout=15, check=False)
    except Exception:
        pass   # Not critical — watcher still works without it


# ── Main watch loop ───────────────────────────────────────────────────────────
print("👀  Watching your device now. Navigate the app and I'll do the rest.")
print("    Press  Ctrl+C  to stop.\n")
print(f"    {'#':<5} {'Screen Name':<38} {'Elements':>8}  Path")
print(f"    {'-'*5} {'-'*38} {'-'*8}  {'-'*20}")

try:
    while True:
        sig_hash, activity, xml = get_screen_state()

        # If the screen changed AND we haven't seen this screen before
        if sig_hash and sig_hash != last_hash and sig_hash not in known_hashes:

            # Wait a moment for the screen to fully settle before capturing
            time.sleep(STABLE_WAIT)

            # Re-read the screen after it has settled
            sig_hash2, activity2, xml2 = get_screen_state()

            # Use the settled version if we got one
            if sig_hash2:
                sig_hash = sig_hash2
                activity = activity2
                xml      = xml2

            # Double-check it's still new after settling
            if sig_hash in known_hashes:
                last_hash = sig_hash
                time.sleep(POLL_INTERVAL)
                continue

            # ── New screen! Record it. ────────────────────────────────────
            visit_count += 1
            session_new += 1
            short_activity = activity.split(".")[-1]
            screen_name    = f"{short_activity}_{visit_count}"

            # Take a screenshot
            screenshot_path = os.path.join(SCREENSHOT_DIR, f"{screen_name}.png")
            try:
                device.screenshot(screenshot_path)
                # Also update live_screen.png so the inspector shows this screen
                shutil.copy2(screenshot_path, LIVE_SCREEN_PATH)
            except Exception as e:
                print(f"  ⚠  Screenshot failed: {e}")
                screenshot_path = None

            # Parse all interactive elements from the detailed XML layout
            try:
                xml_full = device.dump_hierarchy(compressed=False)
                elements = parse_hierarchy(xml_full)
            except Exception:
                elements = []

            # Build a short human-readable path showing the last 2 screens visited
            recent_screens = list(screens.keys())[-2:] if screens else []
            path = ["Manual"] + recent_screens + [screen_name]

            # Save to the screens dictionary
            screens[screen_name] = {
                "activity":         activity,
                "path":             path,
                "screenshot":       screenshot_path,
                "fingerprint_hash": sig_hash,
                "elements":         elements,
            }

            # Remember this hash so we don't record it again
            known_hashes.add(sig_hash)
            last_hash = sig_hash

            # ── Figure out what was tapped to reach this screen ───────────
            tap = recorder.last_tap_before(time.time(), window=3.0)
            tapped_label = None
            if tap and prev_screen_name and prev_elements:
                matched_elem = find_element_at(prev_elements, tap["x"], tap["y"])
                if matched_elem:
                    tapped_label = nice_label(matched_elem)
                    # Record this transition in the nav graph
                    if prev_screen_name not in nav_graph:
                        nav_graph[prev_screen_name] = []
                    # Avoid duplicates
                    already = any(
                        t["leads_to"] == screen_name
                        for t in nav_graph[prev_screen_name]
                    )
                    if not already:
                        nav_graph[prev_screen_name].append({
                            "element":    matched_elem.get("resource_id", ""),
                            "label":      tapped_label,
                            "tap_x":      tap["x"],
                            "tap_y":      tap["y"],
                            "leads_to":   screen_name,
                        })

            # Print a status line
            via = f"via [{tapped_label}]" if tapped_label else ""
            path_preview = " > ".join(path[-2:]) if len(path) >= 2 else "start"
            print(f"  ✨  #{visit_count:<4} {screen_name:<38} {len(elements):>5} el   {via or path_preview}")

            # Update prev-screen tracking for next transition
            prev_screen_name = screen_name
            prev_elements    = elements

            # Save everything and rebuild inspector
            save_map()
            save_nav_graph(nav_graph)
            rebuild_inspector()

        else:
            # Screen hasn't changed — just update last_hash and wait
            if sig_hash:
                last_hash = sig_hash

        time.sleep(POLL_INTERVAL)

except KeyboardInterrupt:
    print()
    print()
    print("⏹   Stopped by user.")
    recorder.stop()
    save_map()
    save_nav_graph(nav_graph)
    rebuild_inspector()

    # ── Final summary ─────────────────────────────────────────────────────────
    print()
    print("=" * 60)
    print("   SESSION COMPLETE")
    print(f"   New screens found this session : {session_new}")
    print(f"   Total screens in map           : {len(screens)}")
    print(f"   Total elements across all maps : {sum(len(s.get('elements',[])) for s in screens.values())}")
    print()
    print(f"   Map saved to  : {os.path.abspath(MAP_FILE)}")
    print()
    print("   Refresh your browser to see all new screens in the inspector.")
    print("=" * 60)
    print()
