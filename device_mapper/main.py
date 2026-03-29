# main.py — Entry point. Run this to start the Device Mapper.
#
# Usage:
#   python main.py
#
# Before running:
#   1. Connect your Android device via USB (or start your emulator).
#   2. Make sure ADB can see it:  adb devices
#   3. Install dependencies:      pip install -r requirements.txt
#   4. Adjust config.py if needed (device ID, timing, depth limits).

import sys
sys.stdout.reconfigure(encoding="utf-8")   # Handles any non-ASCII text in element labels

import os
import time

from analyzer  import ScreenAnalyzer
from config    import MAX_DEPTH, OUTPUT_DIR, SCREENSHOT_DIR
from connector import DeviceConnector
from mapper    import ElementMapper
from navigator import Navigator
from reporter  import Reporter
from tracker   import ScreenTracker


def main():
    print()
    print("=" * 62)
    print("   DEVICE MAPPER  —  ECR App Element Discovery")
    print("   App: com.nayax.pos")
    print("=" * 62)

    # Create output folders
    os.makedirs(OUTPUT_DIR,     exist_ok=True)
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    # ── Connect ──────────────────────────────────────────────────────
    connector = DeviceConnector()
    device    = connector.connect()
    connector.launch_app()

    # ── Initialise components ─────────────────────────────────────────
    analyzer  = ScreenAnalyzer(device)
    navigator = Navigator(device)
    tracker   = ScreenTracker()
    mapper    = ElementMapper()
    reporter  = Reporter(device, mapper)

    # ── DFS exploration ───────────────────────────────────────────────
    # Think of this like walking through a building:
    # Enter a room → note everything inside → open each door → explore that
    # room too → come back → try the next door.

    def dismiss_exit_dialog():
        """
        Handles any 'are you sure you want to exit' style dialog that may appear
        when pressing Back. Checks for common dismiss/cancel button labels first,
        then falls back to resource ID matching for buttons with no visible text.
        """
        # Try by visible button text first
        for text in ["No", "Cancel", "Dismiss", "Close", "Back", "Stay"]:
            try:
                if device(text=text).exists(timeout=1):
                    device(text=text).click()
                    time.sleep(0.8)
                    return
            except Exception:
                pass

        # Fallback: try by resource ID for buttons with no text (like NayaxDialog.NegativeBtn)
        for rid_fragment in ["NegativeBtn", "negative", "cancel", "dismiss", "no", "back"]:
            try:
                el = device(resourceIdMatches=f".*(?i){rid_fragment}.*")
                if el.exists(timeout=1):
                    el.click()
                    time.sleep(0.8)
                    return
            except Exception:
                pass

    def wait_for_stable_screen(timeout=3):
        """
        LESSON FROM OLD PROJECT:
        The old code used bare time.sleep(1) or time.sleep(2) hoping the screen
        loaded in time. This polls until the UI stops changing — much more reliable.
        """
        prev_xml = ""
        deadline = time.time() + timeout
        while time.time() < deadline:
            time.sleep(0.5)
            try:
                xml = device.dump_hierarchy(compressed=True)
                if xml == prev_xml:
                    return      # Screen is stable
                prev_xml = xml
            except Exception:
                pass

    def explore(depth=0, path=None, opener_element=None):
        """
        Recursively explore the current screen.

        opener_element — the element on the PARENT screen that was tapped to reach
        this screen.  This is needed for overlay screens like side-drawers: after
        navigating into a child screen and pressing Back, the drawer closes and we
        land back on the parent.  We re-tap opener_element to restore the drawer
        before continuing with the next item.
        """
        if path is None:
            path = ["App Launch"]

        if depth > MAX_DEPTH:
            print(f"[Explorer] Max depth ({MAX_DEPTH}) reached — backtracking.")
            return

        wait_for_stable_screen()

        # Fingerprint the current screen
        sig = tracker.get_signature(device)

        if tracker.is_visited(sig):
            return  # Already mapped this screen

        tracker.mark_visited(sig)

        # Give the screen a readable name: ActivityName_N
        short_activity = sig["activity"].split(".")[-1]
        screen_name    = f"{short_activity}_{tracker.visit_count}"

        print(f"\n[Explorer] Depth {depth} | {screen_name}")
        print(f"           Path : {' > '.join(path)}")

        # 1. Analyse all elements (with scroll detection)
        elements = analyzer.analyze_screen(screen_name)

        # 2. Annotated screenshot
        # LESSON FROM OLD PROJECT: The old tests never took screenshots on failure.
        # Here we always capture the screen — even if something goes wrong later.
        try:
            screenshot_path = reporter.take_screenshot(screen_name, elements)
        except Exception as e:
            print(f"[Explorer] Screenshot failed: {e}")
            screenshot_path = None

        # 3. Save to mapper
        mapper.add_screen(screen_name, {
            "activity":   sig["activity"],
            "path":       path.copy(),
            "screenshot": screenshot_path,
            "elements":   elements,
        })

        # 4. Try every clickable element to discover new screens
        # Skip giant container boxes — anything filling more than 35% of the screen
        # is almost certainly a background wrapper, not a real button.
        info     = device.info
        scr_w    = info.get("displayWidth",  720)
        scr_h    = info.get("displayHeight", 1280)
        scr_area = scr_w * scr_h

        def is_container(e):
            b = e["bounds"]
            return (b["width"] * b["height"]) > (scr_area * 0.35)

        clickable = [
            e for e in elements
            if e["clickable"] and not e["scrollable"] and not is_container(e)
        ]
        print(f"[Explorer] {len(clickable)} clickable element(s) to try...")

        for elem in clickable:
            label = (
                elem.get("text")
                or elem.get("content_desc")
                or elem.get("resource_id", "").split("/")[-1]
                or "unnamed"
            )

            # Click the element
            try:
                navigator.click_element(elem)
            except Exception as e:
                print(f"[Explorer]   ✗ '{label}' — click failed: {e}")
                continue

            # Check if we landed on a new screen
            new_sig = tracker.get_signature(device)

            if not tracker.is_visited(new_sig):
                print(f"[Explorer]   → '{label}' opened a new screen")
                # Pass this element as opener so the child screen can re-open
                # itself if Back overshoots (e.g. side-drawer closes on Back).
                explore(depth + 1, path + [label], opener_element=elem)
            else:
                print(f"[Explorer]   · '{label}' — same or visited screen")

            # ── Return to where we were ───────────────────────────────────
            navigator.press_back()
            dismiss_exit_dialog()
            wait_for_stable_screen()

            check_sig = tracker.get_signature(device)

            # First safety back if we overshot
            if check_sig["hash"] != sig["hash"]:
                navigator.press_back()
                dismiss_exit_dialog()
                wait_for_stable_screen()
                check_sig = tracker.get_signature(device)

            # ── Drawer / overlay recovery ─────────────────────────────────
            # If we're STILL not back at this screen, it means we came from
            # an overlay (like a side-drawer) that closed when Back was pressed.
            # Re-tap the opener_element (e.g. the hamburger ≡ button) to
            # restore the overlay before trying the next item.
            if check_sig["hash"] != sig["hash"] and opener_element is not None:
                print(f"[Explorer]   ↩ Overlay closed — re-opening via opener...")
                try:
                    navigator.click_element(opener_element)
                    wait_for_stable_screen()
                except Exception as e:
                    print(f"[Explorer]   ✗ Could not re-open overlay: {e}")
                    return  # Can't restore state — give up on remaining items

                # Verify restoration
                check_sig = tracker.get_signature(device)
                if check_sig["hash"] != sig["hash"]:
                    print(f"[Explorer]   ✗ Overlay state could not be restored — stopping this screen")
                    return

        print(f"[Explorer] Done: {screen_name}")

    # ── Start ─────────────────────────────────────────────────────────
    print("\n[Explorer] Starting full-app discovery...\n")
    start = time.time()
    explore()
    elapsed = time.time() - start

    # ── Save outputs ──────────────────────────────────────────────────
    print("\n[Reporter] Saving outputs...")
    reporter.save_json()
    reporter.save_test_helpers()

    # ── Summary ───────────────────────────────────────────────────────
    print()
    print("=" * 62)
    print("  MAPPING COMPLETE")
    print(f"  Time taken   : {elapsed:.0f} seconds")
    print(f"  Screens found: {len(mapper.screens)}")
    print(f"  Total elements: {mapper.total_elements()}")
    print()
    print(mapper.summary())
    print()
    print(f"  Output folder : {os.path.abspath(OUTPUT_DIR)}")
    print("=" * 62)


if __name__ == "__main__":
    main()
