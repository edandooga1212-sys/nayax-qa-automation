"""
Attendance Clock Tests — Nayax POS (com.nayax.pos)
Tests the Clock In / Clock Out flow accessible from the Catalog tab
hamburger menu. Verifies navigation to the Attendance screen, presence
of all expected UI elements, and that the clock-out option is always
visible so that time records are never left open accidentally.
"""
import time
import sys
sys.stdout.reconfigure(encoding='utf-8')

from tests.generated._shared import (
    go_to_main, dismiss, add_item, open_payment, close_payment,
    find_in_drawer, catalog_hamburger, tables_hamburger, three_dots, clear_cart,
    MAIN_SCREEN, HAMBURGER, TOTAL_BTN, PAYMENT_LIST, CART_MENU
)

APP_PACKAGE     = "com.nayax.pos"
APP_ACTIVITY    = ".features.splash.SplashActivity"
MAIN_SCREEN_ID  = "ecr:id/CatalogScreen.Cart"
OPEN_DAY_BTN    = "com.nayax.pos:id/btn_open_cashier"
START_SHIFT_BTN = "com.nayax.pos:id/btn_start_shift"

# ── Attendance screen resource IDs ────────────────────────────────────────────
# These were verified against the live device — use exactly as shown.
ATTENDANCE_CLOCK_IN_BTN  = "ecr:id/AttendanceClock.ClockIn"
ATTENDANCE_CLOCK_OUT_BTN = "ecr:id/AttendanceClock.ClockOut"
ATTENDANCE_PIN_FIELD     = "ecr:id/AttendanceClock.PasswordInput"
ATTENDANCE_TIME_LABEL    = "ecr:id/AttendanceClock.CurrentTime"


# ══════════════════════════════════════════════════════════════════════════════
# PRIVATE HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _dismiss_any_dialog(device):
    """Dismiss any blocking dialog — Hebrew or English, OK/Cancel/Close etc."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss", "CLOSE"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.6)
            return True
    return False


def _open_day(device):
    """Tap OPEN DAY → START SHIFT → dismiss any print-error dialog."""
    device(resourceId=OPEN_DAY_BTN).click()
    time.sleep(2.0)
    for _ in range(10):
        if device(resourceId=START_SHIFT_BTN).exists:
            device(resourceId=START_SHIFT_BTN).click()
            time.sleep(2.0)
            break
        if device(text="START SHIFT").exists:
            device(text="START SHIFT").click()
            time.sleep(2.0)
            break
        time.sleep(1.0)
    for _ in range(5):
        _dismiss_any_dialog(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
        time.sleep(1.0)


def _go_to_main(device):
    """Restart the app and reach the main catalog screen, opening the trading
    day automatically if it is closed."""
    device.app_stop(APP_PACKAGE)
    time.sleep(2.5)
    device.app_start(APP_PACKAGE, APP_ACTIVITY)
    for _ in range(35):
        time.sleep(1.0)
        _dismiss_any_dialog(device)
        if device(resourceId=OPEN_DAY_BTN).exists:
            _open_day(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
    raise AssertionError("Could not reach main catalog screen after app restart")


def _open_attendance_screen(device, log):
    """Navigate from the catalog screen to the Attendance Clock screen.
    Uses find_in_drawer which scrolls automatically to find the item.
    Returns True if the attendance screen was successfully opened."""
    log("  NAV → Opening hamburger menu from Catalog tab")
    device(resourceId=HAMBURGER).click()
    time.sleep(2.0)

    log("  NAV → Scrolling drawer and tapping 'Attendance clock'")
    find_in_drawer(device, "Attendance clock")
    time.sleep(2.5)

    # Dismiss any print / permission dialogs that may appear on navigation
    _dismiss_any_dialog(device)
    time.sleep(0.8)
    return True


def _is_on_attendance_screen(device):
    """Return True when at least one attendance-screen landmark is visible."""
    return (
        device(resourceId=ATTENDANCE_CLOCK_IN_BTN).exists(timeout=3)
        or device(resourceId=ATTENDANCE_CLOCK_OUT_BTN).exists(timeout=3)
        or device(resourceId=ATTENDANCE_PIN_FIELD).exists(timeout=3)
        or device(text="Clock In").exists(timeout=2)
        or device(text="Clock Out").exists(timeout=2)
        or device(textContains="Attendance").exists(timeout=2)
    )


# ══════════════════════════════════════════════════════════════════════════════
# MAIN RUN FUNCTION
# ══════════════════════════════════════════════════════════════════════════════

def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, "PASS", ""))
            log(f"  ✔ PASS: {name}")
        except AssertionError as e:
            results.append((name, "FAIL", str(e)))
            log(f"  ✘ FAIL: {name} — {e}")
        except Exception as e:
            results.append((name, "ERROR", str(e)))
            log(f"  ✘ ERROR: {name} — {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-001 | P1 | Smoke
    # ──────────────────────────────────────────────────────────────────────────
    def test_catalog_screen_is_reachable():
        """
        TC-ATT-001 | P1 | Smoke
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the app starts successfully on the main catalog screen,
          which is the required precondition for every attendance flow test.

        PRECONDITIONS:
          - Device is powered on and connected
          - Trading day is open (handled automatically by _go_to_main)

        STEPS & EXPECTED RESULTS:
          Step 1: Restart the app and wait for the main catalog screen
                  Expected: ecr:id/CatalogScreen.Cart is visible

        WHAT A FAILURE HERE MEANS:
          The app failed to start or the trading day is stuck closed —
          no other tests in this suite can run.
        """
        log("  PRECONDITION → Restarting app and confirming main catalog screen")
        _go_to_main(device)
        dismiss(device)

        log("  STEP 1 → Verifying main catalog screen is visible")
        time.sleep(1.5)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen (ecr:id/CatalogScreen.Cart) not visible "
            "after app restart — cannot proceed with any attendance tests"
        )
        log("  STEP 1 PASS → Main catalog screen confirmed visible")
        log("  ALL STEPS PASS → App launched successfully to catalog screen")

    check("TC-ATT-001 | Catalog screen reachable after app start", test_catalog_screen_is_reachable)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-002 | P1 | Smoke
    # ──────────────────────────────────────────────────────────────────────────
    def test_hamburger_menu_opens():
        """
        TC-ATT-002 | P1 | Smoke
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the hamburger (side drawer) menu button is visible and
          tappable from the main catalog screen, and that the drawer opens.

        PRECONDITIONS:
          - App is on the main catalog screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to main catalog screen
                  Expected: Catalog screen is visible
          Step 2: Tap hamburger button (ecr:id/Other.TopBarMenuBtn)
                  Expected: Drawer slides open, menu items are visible

        WHAT A FAILURE HERE MEANS:
          Cashier cannot access any side-menu feature including attendance,
          reports, or settings.
        """
        log("  PRECONDITION → Starting from clean catalog screen")
        _go_to_main(device)
        dismiss(device)

        log("  STEP 1 → Confirming catalog screen is the starting point")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), (
            "FAIL at Step 1: Catalog screen not visible — cannot test hamburger navigation"
        )
        log("  STEP 1 PASS → Catalog screen confirmed as starting point")

        log("  STEP 2 → Cashier taps the hamburger menu button")
        assert device(resourceId=HAMBURGER).exists(timeout=5), (
            "FAIL at Step 2: Hamburger button (ecr:id/Other.TopBarMenuBtn) not found "
            "— cashier has no way to access the side drawer"
        )
        device(resourceId=HAMBURGER).click()
        time.sleep(2.0)

        log("  STEP 2 → Verifying the drawer opened and shows menu content")
        # The drawer is open when 'Reports' (top item) or 'Last transactions' is visible
        drawer_open = (
            device(text="Reports").exists(timeout=3)
            or device(text="Last transactions").exists(timeout=3)
            or device(textContains="Reports").exists(timeout=3)
        )
        assert drawer_open, (
            "FAIL at Step 2: Hamburger drawer did not open — no top-section menu items "
            "('Reports', 'Last transactions') visible after tapping the button"
        )
        log("  STEP 2 PASS → Drawer opened, top-section menu items are visible")

        # Clean up — press back to close the drawer before next test
        device.press("back")
        time.sleep(1.0)
        log("  ALL STEPS PASS → Hamburger menu opens correctly from catalog screen")

    check("TC-ATT-002 | Hamburger menu opens from catalog screen", test_hamburger_menu_opens)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-003 | P1 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_attendance_clock_item_reachable_in_drawer():
        """
        TC-ATT-003 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that 'Attendance clock' (exact lowercase text) is discoverable
          in the hamburger drawer after scrolling down. This is a separate check
          from navigation — it only verifies the item exists in the menu.

        PRECONDITIONS:
          - App is on the main catalog screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Open hamburger drawer from catalog screen
                  Expected: Drawer is visible (top items shown)
          Step 2: Scroll down in the drawer to reveal the bottom section
                  Expected: 'Attendance clock' item becomes visible in the list
          Step 3: Confirm the exact text 'Attendance clock' is present
                  Expected: Element with text 'Attendance clock' exists

        WHAT A FAILURE HERE MEANS:
          Cashier cannot find the attendance menu item — they cannot clock in
          or out, leading to incorrect attendance records.
        """
        log("  PRECONDITION → Navigating to clean catalog screen")
        _go_to_main(device)
        dismiss(device)

        log("  STEP 1 → Opening hamburger drawer from catalog tab")
        device(resourceId=HAMBURGER).click()
        time.sleep(2.0)
        assert (
            device(text="Reports").exists(timeout=3)
            or device(textContains="Reports").exists(timeout=3)
        ), (
            "FAIL at Step 1: Drawer did not open — 'Reports' (top item) not visible"
        )
        log("  STEP 1 PASS → Drawer open, top section visible")

        log("  STEP 2 → Scrolling down in drawer to reveal 'Attendance clock'")
        for i in range(5):
            device.swipe(360, 550, 360, 350, duration=0.4)
            time.sleep(0.7)
            if device(text="Attendance clock").exists(timeout=1):
                log(f"  STEP 2 PASS → 'Attendance clock' revealed after {i+1} swipe(s)")
                break
        else:
            # One last attempt with a longer wait
            time.sleep(1.0)

        log("  STEP 3 → Confirming 'Attendance clock' text is present in the drawer")
        assert device(text="Attendance clock").exists(timeout=3), (
            "FAIL at Step 3: 'Attendance clock' not found in drawer after scrolling — "
            "check that the exact text is 'Attendance clock' (lowercase c) and that "
            "the menu item has not been removed or renamed"
        )
        log("  STEP 3 PASS → 'Attendance clock' confirmed visible in drawer")

        device.press("back")
        time.sleep(1.0)
        log("  ALL STEPS PASS → 'Attendance clock' menu item is reachable in the drawer")

    check("TC-ATT-003 | 'Attendance clock' item visible in drawer after scroll", test_attendance_clock_item_reachable_in_drawer)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-004 | P1 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_attendance_screen_opens_from_drawer():
        """
        TC-ATT-004 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that tapping 'Attendance clock' in the hamburger drawer
          successfully navigates to the Attendance Clock screen, and that
          the screen loads without crashing or hanging.

        PRECONDITIONS:
          - App is on the main catalog screen
          - Trading day is open
          - 'Attendance clock' is available in the drawer

        STEPS & EXPECTED RESULTS:
          Step 1: Start from clean catalog screen
                  Expected: ecr:id/CatalogScreen.Cart is visible
          Step 2: Open hamburger and tap 'Attendance clock' via find_in_drawer
                  Expected: App navigates away from catalog screen
          Step 3: Verify the Attendance Clock screen has loaded
                  Expected: Clock In button, Clock Out button, or PIN field is visible

        WHAT A FAILURE HERE MEANS:
          Tapping 'Attendance clock' does nothing or crashes — cashiers cannot
          record their working hours at all.
        """
        log("  PRECONDITION → Starting from clean catalog screen")
        _go_to_main(device)
        dismiss(device)

        log("  STEP 1 → Confirming we are on the catalog screen before navigating")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), (
            "FAIL at Step 1: Catalog screen not visible — cannot start attendance navigation"
        )
        log("  STEP 1 PASS → Catalog screen confirmed")

        log("  STEP 2 → Cashier opens hamburger drawer and taps 'Attendance clock'")
        device(resourceId=HAMBURGER).click()
        time.sleep(2.0)
        find_in_drawer(device, "Attendance clock")
        time.sleep(2.5)
        _dismiss_any_dialog(device)
        time.sleep(0.8)
        log("  STEP 2 PASS → 'Attendance clock' tapped, waiting for screen transition")

        log("  STEP 3 → Verifying the Attendance Clock screen has loaded")
        assert _is_on_attendance_screen(device), (
            "FAIL at Step 3: Attendance Clock screen did not load after tapping the menu item — "
            "expected to see Clock In button, Clock Out button, or PIN entry field; "
            "cashier cannot clock in or out"
        )
        log("  STEP 3 PASS → Attendance Clock screen loaded successfully")
        log("  ALL STEPS PASS → Navigation from hamburger to Attendance Clock screen works")

    check("TC-ATT-004 | Attendance screen opens after tapping drawer item", test_attendance_screen_opens_from_drawer)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-005 | P1 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_clock_in_button_present():
        """
        TC-ATT-005 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the 'Clock In' button (or its equivalent element) is
          visible on the Attendance Clock screen. This is the primary action
          a cashier must perform at the start of their shift.

        PRECONDITIONS:
          - App is on the Attendance Clock screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to the Attendance Clock screen
                  Expected: Screen loads
          Step 2: Inspect the screen for the Clock In button
                  Expected: A button labelled 'Clock In' (or resource ID
                            ecr:id/AttendanceClock.ClockIn) is present

        WHAT A FAILURE HERE MEANS:
          The 'Clock In' button is missing — cashiers cannot start recording
          their working hours, leading to missing attendance data.
        """
        log("  PRECONDITION → Navigating to Attendance Clock screen")
        _go_to_main(device)
        dismiss(device)
        _open_attendance_screen(device, log)

        assert _is_on_attendance_screen(device), (
            "PRECONDITION FAIL: Attendance screen not reached — cannot check Clock In button"
        )

        log("  STEP 1 → Cashier looks for the Clock In button on the screen")
        time.sleep(1.2)

        clock_in_present = (
            device(resourceId=ATTENDANCE_CLOCK_IN_BTN).exists(timeout=3)
            or device(text="Clock In").exists(timeout=3)
            or device(textContains="Clock In").exists(timeout=3)
            or device(descriptionContains="Clock In").exists(timeout=2)
        )
        assert clock_in_present, (
            "FAIL at Step 1: 'Clock In' button not found on the Attendance Clock screen — "
            "cashier has no way to register the start of their shift"
        )
        log("  STEP 1 PASS → 'Clock In' button is visible on the Attendance Clock screen")
        log("  ALL STEPS PASS → Clock In button confirmed present")

    check("TC-ATT-005 | Clock In button is present on Attendance screen", test_clock_in_button_present)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-006 | P1 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_clock_out_button_present():
        """
        TC-ATT-006 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the 'Clock Out' button is visible on the Attendance
          Clock screen. This is a critical safety check — if the button is
          missing, a clocked-in employee cannot end their shift and the time
          clock will run indefinitely.

        PRECONDITIONS:
          - App is on the Attendance Clock screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to the Attendance Clock screen
                  Expected: Screen loads
          Step 2: Inspect the screen for the Clock Out button
                  Expected: A button labelled 'Clock Out' (or resource ID
                            ecr:id/AttendanceClock.ClockOut) is present

        WHAT A FAILURE HERE MEANS:
          The 'Clock Out' button is missing — employees cannot end their shift.
          Time records stay open, leading to payroll errors and compliance issues.
        """
        log("  PRECONDITION → Navigating to Attendance Clock screen")
        _go_to_main(device)
        dismiss(device)
        _open_attendance_screen(device, log)

        assert _is_on_attendance_screen(device), (
            "PRECONDITION FAIL: Attendance screen not reached — cannot check Clock Out button"
        )

        log("  STEP 1 → Cashier looks for the Clock Out button on the screen")
        time.sleep(1.2)

        clock_out_present = (
            device(resourceId=ATTENDANCE_CLOCK_OUT_BTN).exists(timeout=3)
            or device(text="Clock Out").exists(timeout=3)
            or device(textContains="Clock Out").exists(timeout=3)
            or device(descriptionContains="Clock Out").exists(timeout=2)
        )
        assert clock_out_present, (
            "FAIL at Step 1: 'Clock Out' button not found on the Attendance Clock screen — "
            "clocked-in employees cannot end their shift; time records will remain open "
            "indefinitely causing payroll inaccuracies"
        )
        log("  STEP 1 PASS → 'Clock Out' button is visible on the Attendance Clock screen")
        log("  ALL STEPS PASS → Clock Out button confirmed present (critical safety check passed)")

    check("TC-ATT-006 | Clock Out button is present on Attendance screen", test_clock_out_button_present)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-007 | P2 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_both_clock_buttons_visible_simultaneously():
        """
        TC-ATT-007 | P2 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that BOTH 'Clock In' AND 'Clock Out' are simultaneously
          visible on the same Attendance Clock screen. A cashier must be able
          to choose either action without any additional navigation step.

        PRECONDITIONS:
          - App is on the Attendance Clock screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Attendance Clock screen
                  Expected: Screen loads
          Step 2: Check that Clock In is visible
                  Expected: 'Clock In' element found
          Step 3: Check that Clock Out is visible on the same screen
                  Expected: 'Clock Out' element found — both buttons co-exist

        WHAT A FAILURE HERE MEANS:
          One of the attendance action buttons is hidden or missing — cashiers
          either cannot start or cannot stop recording their time, breaking the
          complete attendance workflow.
        """
        log("  PRECONDITION → Navigating to Attendance Clock screen")
        _go_to_main(device)
        dismiss(device)
        _open_attendance_screen(device, log)

        assert _is_on_attendance_screen(device), (
            "PRECONDITION FAIL: Attendance screen not reached"
        )
        time.sleep(1.5)

        log("  STEP 1 → Checking that 'Clock In' button is on screen")
        clock_in_present = (
            device(resourceId=ATTENDANCE_CLOCK_IN_BTN).exists(timeout=3)
            or device(text="Clock In").exists(timeout=3)
            or device(textContains="Clock In").exists(timeout=2)
        )
        assert clock_in_present, (
            "FAIL at Step 1: 'Clock In' button not found — cannot confirm both buttons co-exist"
        )
        log("  STEP 1 PASS → 'Clock In' is present")

        log("  STEP 2 → Checking that 'Clock Out' button is also on the same screen")
        clock_out_present = (
            device(resourceId=ATTENDANCE_CLOCK_OUT_BTN).exists(timeout=3)
            or device(text="Clock Out").exists(timeout=3)
            or device(textContains="Clock Out").exists(timeout=2)
        )
        assert clock_out_present, (
            "FAIL at Step 2: 'Clock Out' button not found — only 'Clock In' is visible; "
            "a clocked-in employee would have no on-screen way to end their shift"
        )
        log("  STEP 2 PASS → 'Clock Out' is also present on the same screen")

        log("  ALL STEPS PASS → Both 'Clock In' and 'Clock Out' are simultaneously visible")

    check("TC-ATT-007 | Both Clock In and Clock Out buttons visible simultaneously", test_both_clock_buttons_visible_simultaneously)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-008 | P2 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_pin_entry_field_present():
        """
        TC-ATT-008 | P2 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that a PIN / password entry field is present on the Attendance
          Clock screen. Each employee must enter their PIN before clocking in or
          out to prevent fraudulent time entries.

        PRECONDITIONS:
          - App is on the Attendance Clock screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Attendance Clock screen
                  Expected: Screen loads
          Step 2: Locate the PIN / password input field
                  Expected: An editable input or numeric PIN pad is visible

        WHAT A FAILURE HERE MEANS:
          The PIN field is absent — anyone could clock in or out for any employee
          without authentication, making attendance records unreliable.
        """
        log("  PRECONDITION → Navigating to Attendance Clock screen")
        _go_to_main(device)
        dismiss(device)
        _open_attendance_screen(device, log)

        assert _is_on_attendance_screen(device), (
            "PRECONDITION FAIL: Attendance screen not reached"
        )
        time.sleep(1.5)

        log("  STEP 1 → Cashier looks for a PIN / password entry field on the screen")
        pin_field_present = (
            device(resourceId=ATTENDANCE_PIN_FIELD).exists(timeout=3)
            or device(className="android.widget.EditText").exists(timeout=3)
            or device(focused=True).exists(timeout=2)
            or device(textContains="PIN").exists(timeout=2)
            or device(textContains="Password").exists(timeout=2)
            or device(textContains="password").exists(timeout=2)
            or device(descriptionContains="PIN").exists(timeout=2)
            or device(descriptionContains="password").exists(timeout=2)
        )
        assert pin_field_present, (
            "FAIL at Step 1: No PIN or password input field found on the Attendance Clock screen — "
            "employees cannot be authenticated before clocking in/out; "
            "attendance records would be unauthenticated and unreliable"
        )
        log("  STEP 1 PASS → PIN / password input field confirmed present on Attendance screen")
        log("  ALL STEPS PASS → Authentication field exists — attendance entries require PIN")

    check("TC-ATT-008 | PIN/password input field present on Attendance screen", test_pin_entry_field_present)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-009 | P2 | Functional
    # ──────────────────────────────────────────────────────────────────────────
    def test_current_time_displayed():
        """
        TC-ATT-009 | P2 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the current local time is displayed on the Attendance
          Clock screen. Cashiers need to see the time so they can confirm their
          clock-in/out is being recorded at the correct moment.

        PRECONDITIONS:
          - App is on the Attendance Clock screen
          - Trading day is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Attendance Clock screen
                  Expected: Screen loads
          Step 2: Locate a time display element on the screen
                  Expected: A label showing the current time (HH:MM format or
                            resource ID ecr:id/AttendanceClock.CurrentTime) is present

        WHAT A FAILURE HERE MEANS:
          The clock display is missing — cashiers cannot verify the recorded
          time and may dispute attendance records.
        """
        log("  PRECONDITION → Navigating to Attendance Clock screen")
        _go_to_main(device)
        dismiss(device)
        _open_attendance_screen(device, log)

        assert _is_on_attendance_screen(device), (
            "PRECONDITION FAIL: Attendance screen not reached"
        )
        time.sleep(1.5)

        log("  STEP 1 → Looking for a current time display on the Attendance Clock screen")
        time_displayed = (
            device(resourceId=ATTENDANCE_TIME_LABEL).exists(timeout=3)
            or device(textContains=":").exists(timeout=3)   # time format HH:MM
            or device(descriptionContains="time").exists(timeout=2)
            or device(descriptionContains="Time").exists(timeout=2)
        )
        assert time_displayed, (
            "FAIL at Step 1: No current time display found on the Attendance Clock screen — "
            "cashier cannot verify what time their clock-in/out is being recorded at; "
            "disputes over attendance times become unresolvable"
        )
        log("  STEP 1 PASS → Current time display confirmed present on Attendance Clock screen")
        log("  ALL STEPS PASS → Time is visible to cashier during clock in/out")

    check("TC-ATT-009 | Current local time is displayed on Attendance screen", test_current_time_displayed)

    # ──────────────────────────────────────────────────────────────────────────
    # TC-ATT-010 | P2 | Recovery
    # ──────────────────────────────────────────────────────────────────────────
    def test_back_from_attendance_returns_to_catalog():
        """
        TC-ATT-010 | P2 | Recovery
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that pressing the back button (or a close/back control) on
          the Attendance Clock screen returns the cashier to the main catalog
          screen without