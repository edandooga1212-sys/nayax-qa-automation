"""
Test Suite: Attendance Clock Navigation — Nayax Nova 55F
========================================================
App Package : com.nayax.pos
Device      : Nayax Nova 55F POS terminal

WHAT THIS SUITE COVERS:
  The "Attendance clock" feature lives inside the hamburger (side) drawer,
  below the fold — it is not visible until you scroll down. These tests
  confirm the full navigation path: main screen → hamburger → scroll →
  Attendance screen → Back → main screen.

  They also verify that the Clock In and Clock Out buttons are present on
  the Attendance screen, which are the two core actions employees use every
  shift.

TEST CASES IN THIS FILE:
  TC-ATT-001  Hamburger button exists on main screen              P1 Smoke
  TC-ATT-002  "Attendance clock" option is present in drawer      P1 Functional
  TC-ATT-003  Tapping "Attendance clock" opens Attendance screen  P1 Functional
  TC-ATT-004  Clock In button is present on Attendance screen     P2 Functional
  TC-ATT-005  Clock Out button is present on Attendance screen    P2 Functional
  TC-ATT-006  Back navigation returns to catalog from Attendance  P2 Functional

KNOWN DEVICE FACTS (confirmed from live testing):
  - Drawer is a single scrollable list — no tabs or sections
  - "Attendance clock" is BELOW the fold (exact case: lowercase 'c')
  - Scroll pattern: device.swipe(360, 550, 360, 350, duration=0.4) x3-5
  - Back may show "Are you sure you want to leave?" — dismiss() handles it
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import (
    go_to_main, dismiss, find_in_drawer,
    MAIN_SCREEN, HAMBURGER
)


def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            log(f"  PASS  {name}")
            results.append(("PASS", name))
        except AssertionError as e:
            log(f"  FAIL  {name}")
            log(f"        Reason: {e}")
            results.append(("FAIL", name, str(e)))
        except Exception as e:
            log(f"  ERROR {name}")
            log(f"        Unexpected: {e}")
            results.append(("ERROR", name, str(e)))

    # ══════════════════════════════════════════════════════════════
    #  TC-ATT-001 | P1 | Smoke
    # ══════════════════════════════════════════════════════════════
    def tc_att_001():
        """
        TC-ATT-001 | P1 CRITICAL | Smoke
        ---------------------------------
        WHAT THIS TEST VERIFIES:
          The hamburger menu button (three horizontal lines, top-left corner)
          is visible on the main catalog screen. It is the only entry point
          for reaching the Attendance Clock feature — if it is missing,
          no drawer-based feature is accessible at all.

        PRECONDITIONS:
          - App is freshly launched
          - Trading day is open
          - App is on the main catalog screen

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach the main catalog screen
                  Expected: ecr:id/CatalogScreen.Cart is visible
          Step 2: Check that the hamburger button is present
                  Expected: ecr:id/Other.TopBarMenuBtn is visible in top-left

        WHAT A FAILURE HERE MEANS:
          The hamburger menu button is missing from the main screen. Every
          feature that lives inside the drawer — including Attendance Clock,
          Reports, and ECR Management — is completely unreachable. This is
          a P1 blocker for the entire app.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Confirming main catalog screen is visible")
        # go_to_main() already verified this — give it a moment to settle
        time.sleep(1)
        assert device(resourceId=MAIN_SCREEN).exists(timeout=8), (
            "FAIL at Step 1: Main catalog screen (ecr:id/CatalogScreen.Cart) is not visible "
            "-- app did not reach the catalog after launch"
        )
        log("  STEP 1 PASS -> Main catalog screen is visible")

        log("  STEP 2 -> Checking hamburger button (ecr:id/Other.TopBarMenuBtn) is present")
        assert device(resourceId=HAMBURGER).exists(timeout=3), (
            "FAIL at Step 2: Hamburger button (ecr:id/Other.TopBarMenuBtn) not found on the "
            "main catalog screen -- users cannot open the side drawer at all"
        )
        log("  STEP 2 PASS -> Hamburger button is visible in the top-left corner")
        log("  ALL STEPS PASS -> Hamburger button exists on the main screen")

    check("TC-ATT-001: Hamburger button exists on main screen", tc_att_001)

    # ══════════════════════════════════════════════════════════════
    #  TC-ATT-002 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_att_002():
        """
        TC-ATT-002 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          After opening the hamburger drawer and scrolling down, the text
          "Attendance clock" (exact case — lowercase 'c') is present in
          the drawer list. This item is BELOW the fold on the Nova 55F
          and requires 3–5 downward swipes to bring it into view.

          This test does NOT tap the item — it only confirms it is there.
          If you can see the item, the navigation path is intact.

        PRECONDITIONS:
          - App is on the main catalog screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach main catalog screen
                  Expected: Catalog is visible
          Step 2: Open the hamburger drawer using catalog_hamburger()
                  Expected: Drawer slides open (top items visible)
          Step 3: Scroll down in the drawer 3–5 times to reveal bottom items
                  Expected: "Attendance clock" text becomes visible
          Step 4: Confirm "Attendance clock" text is present
                  Expected: device(text="Attendance clock").exists is True
          Step 5: Close the drawer and return to catalog
                  Expected: Catalog screen is visible again

        WHAT A FAILURE HERE MEANS:
          The "Attendance clock" option is missing from the hamburger drawer.
          Employees cannot clock in or clock out. This may mean the menu item
          was removed, renamed, or the scroll did not reach far enough.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Confirming main catalog screen is visible")
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen not visible"
        )
        log("  STEP 1 PASS -> Main catalog screen is visible")

        log("  STEP 2 -> Opening hamburger drawer")
        # go_to_main already placed us on Catalog tab — just tap hamburger directly
        device(resourceId=HAMBURGER).click()
        time.sleep(1.5)
        dismiss(device)
        log("  STEP 2 PASS -> Drawer opened")

        log("  STEP 3 -> Scrolling down in the drawer to reveal 'Attendance clock'")
        # 'Attendance clock' is below the fold — scroll down 3-5 times
        found = device(text="Attendance clock").exists
        if not found:
            log("  STEP 3 INFO -> Item not visible yet — scrolling down in drawer")
            for i in range(5):
                device.swipe(360, 550, 360, 350, duration=0.4)
                time.sleep(0.8)
                if device(text="Attendance clock").exists:
                    found = True
                    log(f"  STEP 3 INFO -> Found 'Attendance clock' after {i + 1} scroll(s)")
                    break
        assert found, (
            "FAIL at Step 3: 'Attendance clock' not found in the side drawer after scrolling "
            "down 5 times -- item may be missing, renamed, or the drawer layout has changed. "
            "NOTE: Exact text is 'Attendance clock' (lowercase c)"
        )
        log("  STEP 3 PASS -> 'Attendance clock' is visible in the drawer")

        log("  STEP 4 -> Confirming 'Attendance clock' text is present (final check)")
        assert device(text="Attendance clock").exists, (
            "FAIL at Step 4: 'Attendance clock' disappeared between scroll and final check"
        )
        log("  STEP 4 PASS -> 'Attendance clock' confirmed present in drawer")

        log("  STEP 5 -> Closing drawer and returning to catalog")
        device.press("back")
        time.sleep(1.2)
        dismiss(device)
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 5: Main catalog screen not visible after closing drawer"
        )
        log("  STEP 5 PASS -> Drawer closed, returned to catalog")
        log("  ALL STEPS PASS -> 'Attendance clock' option is present in the drawer")

    check("TC-ATT-002: 'Attendance clock' option is present in drawer", tc_att_002)

    # ══════════════════════════════════════════════════════════════
    #  TC-ATT-003 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_att_003():
        """
        TC-ATT-003 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          Tapping "Attendance clock" in the hamburger drawer actually opens
          the Attendance screen. This tests the full navigation path:
          main screen → hamburger → scroll → tap "Attendance clock" →
          Attendance screen is displayed.

          The Attendance screen is detected by checking for any of these:
            - ecr:id/AttendanceScreen.ClockIn
            - ecr:id/AttendanceScreen.ClockOut
            - Text "Clock In"
            - Text "Clock Out"
            - Text "Attendance"

        PRECONDITIONS:
          - App is on the main catalog screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach main catalog screen
                  Expected: Catalog is visible
          Step 2: Open the hamburger drawer
                  Expected: Drawer slides open
          Step 3: Scroll down and tap "Attendance clock"
                  Expected: App navigates away from catalog
          Step 4: Verify the Attendance screen has opened
                  Expected: At least one attendance-related element is visible

        WHAT A FAILURE HERE MEANS:
          Tapping "Attendance clock" in the drawer does nothing, or it
          navigates to the wrong screen. Employees cannot reach the
          clock-in/clock-out interface.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Confirming main catalog screen is visible")
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen not visible"
        )
        log("  STEP 1 PASS -> Main catalog screen is visible")

        log("  STEP 2 -> Opening hamburger drawer")
        # go_to_main already placed us on Catalog tab — just tap hamburger directly
        device(resourceId=HAMBURGER).click()
        time.sleep(1.5)
        dismiss(device)
        log("  STEP 2 PASS -> Drawer opened")

        log("  STEP 3 -> Scrolling down and tapping 'Attendance clock'")
        tapped = find_in_drawer(device, "Attendance clock", max_scrolls=5)
        assert tapped, (
            "FAIL at Step 3: 'Attendance clock' was not found in the drawer after scrolling "
            "-- could not tap it. NOTE: Exact text is 'Attendance clock' (lowercase c)"
        )
        time.sleep(2)
        log("  STEP 3 PASS -> 'Attendance clock' found and tapped")

        log("  STEP 4 -> Verifying the Attendance screen has opened")
        attendance_screen_visible = (
            device(resourceId="ecr:id/AttendanceScreen.ClockIn").exists or
            device(resourceId="ecr:id/AttendanceScreen.ClockOut").exists or
            device(text="Clock In").exists or
            device(text="Clock Out").exists or
            device(text="Attendance").exists
        )
        assert attendance_screen_visible, (
            "FAIL at Step 4: After tapping 'Attendance clock', the Attendance screen did not open. "
            "Checked for: ecr:id/AttendanceScreen.ClockIn, ecr:id/AttendanceScreen.ClockOut, "
            "text 'Clock In', text 'Clock Out', text 'Attendance'. None were found. "
            "The tap may have failed or the screen navigated somewhere unexpected."
        )
        log("  STEP 4 PASS -> Attendance screen is open and showing attendance content")
        log("  ALL STEPS PASS -> Tapping 'Attendance clock' successfully opens Attendance screen")

    check("TC-ATT-003: Tapping 'Attendance clock' opens the Attendance screen", tc_att_003)

    # ══════════════════════════════════════════════════════════════
    #  TC-ATT-004 | P2 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_att_004():
        """
        TC-ATT-004 | P2 HIGH | Functional
        ----------------------------------
        WHAT THIS TEST VERIFIES:
          Once on the Attendance screen, the "Clock In" button is visible.
          Clock In is the primary action an employee takes at the start of
          a shift. Without this button, employees cannot record their
          start-of-shift time.

          The button is detected by checking:
            - ecr:id/AttendanceScreen.ClockIn  (resource ID)
            - text "Clock In"                  (text fallback)

        PRECONDITIONS:
          - App has navigated to the Attendance screen (via hamburger → scroll
            → "Attendance clock")

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach main catalog screen
                  Expected: Catalog is visible
          Step 2: Open drawer and tap "Attendance clock"
                  Expected: Attendance screen opens
          Step 3: Confirm "Clock In" button is present on the screen
                  Expected: Clock In element exists

        WHAT A FAILURE HERE MEANS:
          The Clock In button is missing from the Attendance screen.
          Employees cannot record the start of their shift. This may mean
          the attendance screen loaded partially, or the UI has changed.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Confirming main catalog screen is visible")
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen not visible"
        )
        log("  STEP 1 PASS -> Main catalog screen is visible")

        log("  STEP 2 -> Opening drawer and navigating to Attendance screen")
        device(resourceId=HAMBURGER).click()
        time.sleep(1.5)
        dismiss(device)
        tapped = find_in_drawer(device, "Attendance clock", max_scrolls=6)
        assert tapped, (
            "FAIL at Step 2: Could not find or tap 'Attendance clock' in the drawer -- "
            "cannot proceed to check Clock In button"
        )
        time.sleep(2)
        log("  STEP 2 PASS -> Attendance screen opened")

        log("  STEP 3 -> Checking that 'Clock In' button is present on Attendance screen")
        clock_in_present = (
            device(resourceId="ecr:id/AttendanceScreen.ClockIn").exists or
            device(text="Clock In").exists
        )
        assert clock_in_present, (
            "FAIL at Step 3: 'Clock In' button not found on the Attendance screen. "
            "Checked ecr:id/AttendanceScreen.ClockIn and text 'Clock In'. "
            "Employees cannot record the start of their shift."
        )
        log("  STEP 3 PASS -> 'Clock In' button is present on the Attendance screen")
        log("  ALL STEPS PASS -> Clock In button is visible on the Attendance screen")

    check("TC-ATT-004: Clock In button is present on Attendance screen", tc_att_004)

    # ══════════════════════════════════════════════════════════════
    #  TC-ATT-005 | P2 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_att_005():
        """
        TC-ATT-005 | P2 HIGH | Functional
        ----------------------------------
        WHAT THIS TEST VERIFIES:
          Once on the Attendance screen, the "Clock Out" button is visible.
          Clock Out is the primary action an employee takes at the end of
          a shift. Without this button, employees cannot record their
          end-of-shift time, which can cause payroll and audit issues.

          The button is detected by checking:
            - ecr:id/AttendanceScreen.ClockOut  (resource ID)
            - text "Clock Out"                  (text fallback)

        PRECONDITIONS:
          - App has navigated to the Attendance screen (via hamburger → scroll
            → "Attendance clock")

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach main catalog screen
                  Expected: Catalog is visible
          Step 2: Open drawer and tap "Attendance clock"
                  Expected: Attendance screen opens
          Step 3: Confirm "Clock Out" button is present on the screen
                  Expected: Clock Out element exists

        WHAT A FAILURE HERE MEANS:
          The Clock Out button is missing from the Attendance screen.
          Employees cannot record the end of their shift. Payroll reporting
          and shift records will be incomplete.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Confirming main catalog screen is visible")
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen not visible"
        )
        log("  STEP 1 PASS -> Main catalog screen is visible")

        log("  STEP 2 -> Opening drawer and navigating to Attendance screen")
        device(resourceId=HAMBURGER).click()
        time.sleep(1.5)
        dismiss(device)
        tapped = find_in_drawer(device, "Attendance clock", max_scrolls=6)
        assert tapped, (
            "FAIL at Step 2: Could not find or tap 'Attendance clock' in the drawer -- "
            "cannot proceed to check Clock Out button"
        )
        time.sleep(2)
        log("  STEP 2 PASS -> Attendance screen opened")

        log("  STEP 3 -> Checking that 'Clock Out' button is present on Attendance screen")
        clock_out_present = (
            device(resourceId="ecr:id/AttendanceScreen.ClockOut").exists or
            device(text="Clock Out").exists
        )
        assert clock_out_present, (
            "FAIL at Step 3: 'Clock Out' button not found on the Attendance screen. "
            "Checked ecr:id/AttendanceScreen.ClockOut and text 'Clock Out'. "
            "Employees cannot record the end of their shift."
        )
        log("  STEP 3 PASS -> 'Clock Out' button is present on the Attendance screen")
        log("  ALL STEPS PASS -> Clock Out button is visible on the Attendance screen")

    check("TC-ATT-005: Clock Out button is present on Attendance screen", tc_att_005)

    # ══════════════════════════════════════════════════════════════
    #  TC-ATT-006 | P2 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_att_006():
        """
        TC-ATT-006 | P2 HIGH | Functional
        ----------------------------------
        WHAT THIS TEST VERIFIES:
          After opening the Attendance screen, pressing the Back button
          returns the user to the main catalog screen cleanly.

          On this device, pressing Back from the Attendance screen may show
          a confirmation dialog: "Are you sure you want to leave?" with
          "No" and "Yes" buttons. The dismiss() helper handles this by
          tapping "No" (stay on current screen). If "No" dismisses the
          dialog but keeps us on the Attendance screen, a second Back press
          is used with dismiss() trying "Yes" or relying on natural Back behavior.

          The test confirms the catalog (ecr:id/CatalogScreen.Cart) is
          visible after the Back navigation sequence completes.

        PRECONDITIONS:
          - App has navigated to the Attendance screen (via hamburger → scroll
            → "Attendance clock")

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach main catalog screen
                  Expected: Catalog is visible
          Step 2: Open drawer and tap "Attendance clock"
                  Expected: Attendance screen opens
          Step 3: Press Back to leave the Attendance screen
                  Expected: "Are you sure?" dialog may appear — dismiss() handles it
          Step 4: Verify the main catalog screen is now visible
                  Expected: ecr:id/CatalogScreen.Cart is visible

        WHAT A FAILURE HERE MEANS:
          The user is stuck on the Attendance screen and cannot return to
          the catalog. They cannot process sales or access other features
          until the app is restarted. This is a navigation regression.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Confirming main catalog screen is visible")
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen not visible"
        )
        log("  STEP 1 PASS -> Main catalog screen is visible")

        log("  STEP 2 -> Opening drawer and navigating to Attendance screen")
        device(resourceId=HAMBURGER).click()
        time.sleep(1.5)
        dismiss(device)
        tapped = find_in_drawer(device, "Attendance clock", max_scrolls=6)
        assert tapped, (
            "FAIL at Step 2: Could not find or tap 'Attendance clock' in the drawer -- "
            "cannot proceed to test Back navigation"
        )
        time.sleep(2)
        # Confirm we are on the Attendance screen before pressing Back
        attendance_open = (
            device(resourceId="ecr:id/AttendanceScreen.ClockIn").exists or
            device(resourceId="ecr:id/AttendanceScreen.ClockOut").exists or
            device(text="Clock In").exists or
            device(text="Clock Out").exists or
            device(text="Attendance").exists
        )
        assert attendance_open, (
            "FAIL at Step 2: After tapping 'Attendance clock', the Attendance screen "
            "does not appear to be open -- cannot test Back navigation from it"
        )
        log("  STEP 2 PASS -> Attendance screen is open")

        log("  STEP 3 -> Pressing Back to leave Attendance screen")
        device.press("back")
        time.sleep(1.5)
        # Pressing Back may trigger "Are you sure you want to leave?" dialog.
        # dismiss() taps "No" which closes the dialog. If we are still on
        # Attendance after that, press Back once more.
        dismiss(device)
        time.sleep(1)
        if not device(resourceId=MAIN_SCREEN).exists(timeout=2):
            log("  STEP 3 INFO -> Still not on catalog -- pressing Back once more")
            device.press("back")
            time.sleep(1.5)
            dismiss(device)
            time.sleep(1)
        log("  STEP 3 PASS -> Back navigation and any exit dialog handled")

        log("  STEP 4 -> Verifying main catalog screen is now visible")
        assert device(resourceId=MAIN_SCREEN).exists(timeout=5), (
            "FAIL at Step 4: Main catalog screen (ecr:id/CatalogScreen.Cart) is not visible "
            "after pressing Back from the Attendance screen. The user may be stuck and "
            "unable to return to the catalog without restarting the app."
        )
        log("  STEP 4 PASS -> Main catalog screen is visible after pressing Back")
        log("  ALL STEPS PASS -> Back navigation from Attendance screen returns to catalog")

    check("TC-ATT-006: Back navigation returns to catalog from Attendance screen", tc_att_006)

    return results
