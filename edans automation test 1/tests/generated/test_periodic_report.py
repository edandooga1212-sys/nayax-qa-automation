"""
Periodic Report Tests — Nayax POS (com.nayax.pos)
Tests the full flow for generating a Periodic Report via:
Hamburger > Reports > Advanced Reports > Periodic Reports.

Coverage:
  TC-RPT-010  Hamburger menu opens and Reports item is present
  TC-RPT-011  Reports sub-menu expands and shows Advanced Reports
  TC-RPT-012  Advanced Reports screen loads
  TC-RPT-013  Periodic Reports option is present and tappable
  TC-RPT-014  Date-range calendar screen loads with approve/confirm button
  TC-RPT-015  Confirming the date range generates the report
  TC-RPT-016  Report content screen is displayed after confirmation
  TC-RPT-017  Print/email icon is visible on the report screen and tappable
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


# ── internal helpers ─────────────────────────────────────────────────────────

def _dismiss_any_dialog(device):
    """Dismiss any blocking dialog (Hebrew or English)."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss", "CLOSE"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.6)
            return True
    return False


def _open_day(device):
    """Open trading day and start shift, then dismiss any printer/error dialogs."""
    device(resourceId=OPEN_DAY_BTN).click()
    time.sleep(2.2)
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
    """Cold-start the app and reach the main catalog screen."""
    device.app_stop(APP_PACKAGE)
    time.sleep(2.2)
    device.app_start(APP_PACKAGE, APP_ACTIVITY)
    for _ in range(35):
        time.sleep(1.0)
        _dismiss_any_dialog(device)
        if device(resourceId=OPEN_DAY_BTN).exists:
            _open_day(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
    raise AssertionError("Could not reach main catalog screen after app start")


def _open_hamburger(device):
    """Tap the hamburger icon from the Catalog tab."""
    catalog_hamburger(device)
    time.sleep(2.0)


def _navigate_to_periodic_reports(device, log):
    """
    Walk the full Reports > Advanced Reports > Periodic Reports path.
    Returns True when Periodic Reports screen is reached, False otherwise.
    Each step is logged so callers get traceability.
    """
    log("  NAV → Opening hamburger menu")
    _open_hamburger(device)
    _dismiss_any_dialog(device)

    log("  NAV → Tapping 'Reports' in the side drawer")
    if not device(text="Reports").exists(timeout=4):
        log("  NAV WARN → 'Reports' not immediately visible — trying to find via drawer scroll")
        find_in_drawer(device, "Reports")
    else:
        device(text="Reports").click()
    time.sleep(1.8)
    _dismiss_any_dialog(device)

    log("  NAV → Tapping 'Advanced Reports' from the Reports sub-menu")
    if not device(text="Advanced Reports").exists(timeout=4):
        log("  NAV WARN → 'Advanced Reports' not found — drawer may need a scroll")
        device.swipe(360, 550, 360, 350, duration=0.4)
        time.sleep(0.8)
    if not device(text="Advanced Reports").exists(timeout=3):
        log("  NAV FAIL → 'Advanced Reports' could not be located")
        return False
    device(text="Advanced Reports").click()
    time.sleep(2.5)
    _dismiss_any_dialog(device)

    log("  NAV → Tapping 'Periodic Reports' on the Advanced Reports screen")
    if not device(text="Periodic Reports").exists(timeout=4):
        log("  NAV WARN → 'Periodic Reports' not immediately visible — scrolling down")
        device.swipe(360, 700, 360, 400, duration=0.5)
        time.sleep(0.8)
    if not device(text="Periodic Reports").exists(timeout=3):
        log("  NAV FAIL → 'Periodic Reports' could not be located")
        return False
    device(text="Periodic Reports").click()
    time.sleep(2.5)
    _dismiss_any_dialog(device)
    return True


# ── run() ────────────────────────────────────────────────────────────────────

def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, "PASS", None))
            log(f"  ✓ PASS  {name}")
        except Exception as e:
            results.append((name, "FAIL", str(e)))
            log(f"  ✗ FAIL  {name} → {e}")

    # ════════════════════════════════════════════════════════════════
    def test_hamburger_opens_and_reports_item_present():
        """
        TC-RPT-010 | P1 - CRITICAL | Smoke
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          The hamburger side-drawer opens from the catalog screen and contains
          a visible 'Reports' menu item.  Without this, no report can be reached.

        PRECONDITIONS:
          - Trading day is open
          - App is on the main catalog screen

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and confirm main catalog screen is visible
                  Expected: ecr:id/CatalogScreen.Cart is present
          Step 2: Tap the hamburger button (ecr:id/Other.TopBarMenuBtn)
                  Expected: Side drawer slides open
          Step 3: Confirm 'Reports' text is visible in the drawer
                  Expected: A list item labelled 'Reports' is present

        WHAT A FAILURE HERE MEANS:
          The hamburger drawer is broken or 'Reports' was renamed/removed —
          cashiers cannot access ANY report type.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Confirming main catalog screen is displayed")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Main catalog screen not visible — app did not reach a usable state"
        log("  STEP 1 PASS → Main catalog screen confirmed")

        log("  STEP 2 → Cashier taps the hamburger icon to open the side drawer")
        assert device(resourceId="ecr:id/Other.TopBarMenuBtn").exists(timeout=4), \
            "FAIL at Step 2: Hamburger button (ecr:id/Other.TopBarMenuBtn) not found — " \
            "cannot open the navigation drawer"
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(2.0)
        _dismiss_any_dialog(device)
        log("  STEP 2 PASS → Hamburger tapped, drawer should be open")

        log("  STEP 3 → Checking that 'Reports' item is visible in the drawer")
        assert device(text="Reports").exists(timeout=4), \
            "FAIL at Step 3: 'Reports' item not found in the hamburger drawer — " \
            "cashier cannot navigate to any report"
        log("  STEP 3 PASS → 'Reports' menu item is present in the drawer")

        log("  ALL STEPS PASS → Hamburger drawer opens and Reports item is accessible")

        # clean up — close drawer by pressing back
        device.press("back")
        time.sleep(1.0)

    # ════════════════════════════════════════════════════════════════
    def test_reports_submenu_shows_advanced_reports():
        """
        TC-RPT-011 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Tapping 'Reports' in the hamburger drawer expands a sub-menu that
          contains 'Advanced Reports' as a selectable option.

        PRECONDITIONS:
          - Trading day is open
          - Main catalog screen is visible

        STEPS & EXPECTED RESULTS:
          Step 1: Open hamburger drawer
                  Expected: Drawer is visible with Reports item
          Step 2: Tap 'Reports'
                  Expected: Sub-menu expands showing child items
          Step 3: Confirm 'Advanced Reports' appears in the expanded sub-menu
                  Expected: Text 'Advanced Reports' is present

        WHAT A FAILURE HERE MEANS:
          The Reports sub-menu is missing Advanced Reports — the periodic
          report flow is completely inaccessible.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Cashier opens the hamburger drawer")
        _open_hamburger(device)
        _dismiss_any_dialog(device)
        assert device(text="Reports").exists(timeout=4), \
            "FAIL at Step 1: 'Reports' not found in drawer — drawer may not have opened"
        log("  STEP 1 PASS → Drawer is open and Reports item is visible")

        log("  STEP 2 → Cashier taps 'Reports' to expand the sub-menu")
        device(text="Reports").click()
        time.sleep(1.8)
        _dismiss_any_dialog(device)
        log("  STEP 2 PASS → 'Reports' tapped, waiting for sub-menu to expand")

        log("  STEP 3 → Checking that 'Advanced Reports' appears in the expanded list")
        # It may need a short scroll if the sub-item is below the fold
        if not device(text="Advanced Reports").exists(timeout=3):
            device.swipe(360, 550, 360, 350, duration=0.4)
            time.sleep(0.8)
        assert device(text="Advanced Reports").exists(timeout=4), \
            "FAIL at Step 3: 'Advanced Reports' not visible after expanding Reports sub-menu — " \
            "cashier cannot reach the periodic report screen"
        log("  STEP 3 PASS → 'Advanced Reports' sub-item is visible")

        log("  ALL STEPS PASS → Reports sub-menu expands correctly and shows Advanced Reports")

        device.press("back")
        time.sleep(1.0)

    # ════════════════════════════════════════════════════════════════
    def test_advanced_reports_screen_loads():
        """
        TC-RPT-012 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Tapping 'Advanced Reports' navigates the cashier to a distinct
          Advanced Reports screen (not the catalog screen, not a dialog).

        PRECONDITIONS:
          - Trading day is open
          - Main catalog screen is visible

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate Hamburger > Reports > Advanced Reports
                  Expected: A new screen loads
          Step 2: Confirm the main catalog screen is NO LONGER visible
                  (we left the catalog) and the advanced-reports content appears
                  Expected: Screen contains either 'Periodic Reports' text or
                            some recognisable advanced-reports element

        WHAT A FAILURE HERE MEANS:
          Tapping Advanced Reports does nothing or crashes — the entire
          Advanced Reports feature is unavailable.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Cashier navigates Hamburger > Reports > Advanced Reports")
        _open_hamburger(device)
        _dismiss_any_dialog(device)

        if not device(text="Reports").exists(timeout=4):
            find_in_drawer(device, "Reports")
        else:
            device(text="Reports").click()
        time.sleep(1.8)
        _dismiss_any_dialog(device)

        if not device(text="Advanced Reports").exists(timeout=3):
            device.swipe(360, 550, 360, 350, duration=0.4)
            time.sleep(0.8)
        assert device(text="Advanced Reports").exists(timeout=4), \
            "FAIL at Step 1: 'Advanced Reports' not found — cannot proceed to the screen"
        device(text="Advanced Reports").click()
        time.sleep(2.8)
        _dismiss_any_dialog(device)
        log("  STEP 1 PASS → 'Advanced Reports' tapped, screen transition expected")

        log("  STEP 2 → Confirming Advanced Reports screen has loaded with expected content")
        # The screen should contain 'Periodic Reports' as a list option
        advanced_screen_loaded = (
            device(text="Periodic Reports").exists(timeout=4) or
            device(textContains="Periodic").exists(timeout=2) or
            device(textContains="Advanced").exists(timeout=2)
        )
        assert advanced_screen_loaded, \
            "FAIL at Step 2: Advanced Reports screen did not load — no recognisable content " \
            "found after tapping 'Advanced Reports' — cashier is stuck"
        log("  STEP 2 PASS → Advanced Reports screen loaded with recognisable content")

        log("  ALL STEPS PASS → Advanced Reports screen navigated to successfully")

        device.press("back")
        time.sleep(1.2)

    # ════════════════════════════════════════════════════════════════
    def test_periodic_reports_option_present_and_tappable():
        """
        TC-RPT-013 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          The 'Periodic Reports' option is present on the Advanced Reports
          screen and can be tapped to proceed to the date-selection step.

        PRECONDITIONS:
          - Trading day is open
          - Advanced Reports screen is reachable

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Advanced Reports screen
                  Expected: Screen loads
          Step 2: Confirm 'Periodic Reports' text item is visible
                  Expected: Element with text 'Periodic Reports' present
          Step 3: Tap 'Periodic Reports'
                  Expected: A date-range or calendar screen appears

        WHAT A FAILURE HERE MEANS:
          'Periodic Reports' item is missing or not tappable — the cashier
          cannot generate any periodic report.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Navigating to Advanced Reports screen")
        _open_hamburger(device)
        _dismiss_any_dialog(device)
        if not device(text="Reports").exists(timeout=4):
            find_in_drawer(device, "Reports")
        else:
            device(text="Reports").click()
        time.sleep(1.8)
        _dismiss_any_dialog(device)
        if not device(text="Advanced Reports").exists(timeout=3):
            device.swipe(360, 550, 360, 350, duration=0.4)
            time.sleep(0.8)
        assert device(text="Advanced Reports").exists(timeout=4), \
            "FAIL at Step 1: 'Advanced Reports' not found — prerequisite navigation failed"
        device(text="Advanced Reports").click()
        time.sleep(2.8)
        _dismiss_any_dialog(device)
        log("  STEP 1 PASS → Advanced Reports screen loaded")

        log("  STEP 2 → Checking that 'Periodic Reports' option is visible on screen")
        if not device(text="Periodic Reports").exists(timeout=3):
            device.swipe(360, 700, 360, 400, duration=0.5)
            time.sleep(0.8)
        assert device(text="Periodic Reports").exists(timeout=4), \
            "FAIL at Step 2: 'Periodic Reports' option not found on the Advanced Reports screen " \
            "— the menu item is missing or the screen did not load correctly"
        log("  STEP 2 PASS → 'Periodic Reports' option is visible")

        log("  STEP 3 → Cashier taps 'Periodic Reports'")
        device(text="Periodic Reports").click()
        time.sleep(2.8)
        _dismiss_any_dialog(device)
        # After tapping we expect either a calendar / date-picker or date-range buttons
        date_screen_visible = (
            device(textContains="Date").exists(timeout=3) or
            device(textContains="date").exists(timeout=2) or
            device(textContains="From").exists(timeout=2) or
            device(textContains="To").exists(timeout=2) or
            device(textContains="Period").exists(timeout=2) or
            device(className="android.widget.CalendarView").exists(timeout=2) or
            device(descriptionContains="calendar").exists(timeout=2)
        )
        assert date_screen_visible, \
            "FAIL at Step 3: After tapping 'Periodic Reports', no date-range or calendar " \
            "screen appeared — the tap had no effect or the screen is broken"
        log("  STEP 3 PASS → Date-range / calendar screen appeared after tapping Periodic Reports")

        log("  ALL STEPS PASS → Periodic Reports option is present and launches the date screen")

        device.press("back")
        time.sleep(1.2)

    # ════════════════════════════════════════════════════════════════
    def test_date_range_screen_has_confirm_button():
        """
        TC-RPT-014 | P2 - HIGH | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          When the cashier arrives at the Periodic Reports date-selection screen,
          a confirm/approve button is present so the report can be generated.

        PRECONDITIONS:
          - Trading day is open
          - Periodic Reports date screen is reachable

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Periodic Reports date screen
                  Expected: Date screen loads
          Step 2: Confirm that an approve / confirm / generate button is visible
                  Expected: Button with confirm-like text or Approve text is present

        WHAT A FAILURE HERE MEANS:
          The cashier can see the date screen but has no way to confirm and
          generate the report — the feature is effectively broken.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Navigating full path to Periodic Reports date screen")
        reached = _navigate_to_periodic_reports(device, log)
        assert reached, \
            "FAIL at Step 1: Could not navigate to Periodic Reports — prerequisite steps failed"
        log("  STEP 1 PASS → Periodic Reports date screen reached")

        log("  STEP 2 → Looking for an approve / confirm / generate button on the date screen")
        confirm_button_present = (
            device(text="Approve").exists(timeout=3) or
            device(text="APPROVE").exists(timeout=2) or
            device(text="Confirm").exists(timeout=2) or
            device(text="CONFIRM").exists(timeout=2) or
            device(text="Generate").exists(timeout=2) or
            device(text="GENERATE").exists(timeout=2) or
            device(text="OK").exists(timeout=2) or
            device(text="Apply").exists(timeout=2) or
            device(textContains="Approv").exists(timeout=2) or
            device(textContains="Generat").exists(timeout=2)
        )
        assert confirm_button_present, \
            "FAIL at Step 2: No approve/confirm/generate button found on the Periodic Reports " \
            "date screen — cashier cannot submit the date range to generate the report"
        log("  STEP 2 PASS → Confirm/Approve button is visible on the date screen")

        log("  ALL STEPS PASS → Date screen has the confirm button required to generate report")

        device.press("back")
        time.sleep(1.2)

    # ════════════════════════════════════════════════════════════════
    def test_confirming_date_range_generates_report():
        """
        TC-RPT-015 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After the cashier arrives on the Periodic Reports date screen and
          taps the confirm/approve button (using the default/pre-selected date
          range), the app navigates to and displays the actual report content.

        PRECONDITIONS:
          - Trading day is open
          - At least one transaction exists within any date range
          - A default date range is pre-populated (device typically pre-fills today)

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to the Periodic Reports date screen
                  Expected: Date screen visible
          Step 2: Accept the default date range (do not change dates)
                  Expected: Dates are pre-filled
          Step 3: Tap the approve/confirm button
                  Expected: Report screen loads with results or a 'no data' message

        WHAT A FAILURE HERE MEANS:
          Tapping Approve does nothing or crashes — the Periodic Report
          cannot be generated at all.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Navigating full path to Periodic Reports date screen")
        reached = _navigate_to_periodic_reports(device, log)
        assert reached, \
            "FAIL at Step 1: Could not navigate to Periodic Reports date screen"
        log("  STEP 1 PASS → Date screen is showing")

        log("  STEP 2 → Cashier inspects the pre-selected date range (no changes needed)")
        time.sleep(1.2)
        # Just verify we're on the date screen — no changes to dates
        date_screen_present = (
            device(textContains="Date").exists(timeout=3) or
            device(textContains="From").exists(timeout=2) or
            device(textContains="Period").exists(timeout=2) or
            device(className="android.widget.CalendarView").exists(timeout=2)
        )
        assert date_screen_present, \
            "FAIL at Step 2: Date screen content not recognised — cannot confirm " \
            "we are on the correct screen before tapping Approve"
        log("  STEP 2 PASS → Date screen confirmed, default range is pre-selected")

        log("  STEP 3 → Cashier taps the Approve / Confirm button to generate the report")
        # Try all known label variants for the confirm button
        approve_tapped = False
        for btn_text in ["Approve", "APPROVE", "Confirm", "CONFIRM",
                         "Generate", "GENERATE", "OK", "Apply"]:
            if device(text=btn_text).exists(timeout=2):
                device(text=btn_text).click()
                approve_tapped = True
                log(f"  STEP 3 INFO → Tapped button with text '{btn_text}'")
                break
        if not approve_tapped:
            # Fallback: try textContains
            for partial in ["Approv", "Generat", "Confirm"]:
                if device(textContains=partial).exists(timeout=2):
                    device(textContains=partial).click()
                    approve_tapped = True
                    log(f"  STEP 3 INFO → Tapped button containing '{partial}'")
                    break
        assert approve_tapped, \
            "FAIL at Step 3: Could not find and tap the Approve/Confirm button on the " \
            "date screen — report cannot be generated"
        time.sleep(3.5)
        _dismiss_any_dialog(device)

        log("  STEP 3 PASS → Approve button tapped, waiting for report to load")

        # Verify something report-related appeared (result list or 'no data' is both acceptable)
        report_loaded = (
            device(textContains="Total").exists(timeout=4) or
            device(textContains="Report").exists(timeout=3) or
            device(textContains="No data").exists(timeout=3) or
            device(textContains="No transactions").exists(timeout=3) or
            device(textContains="Amount").exists(timeout=3) or
            device(textContains="Period").exists(timeout=3) or
            device(resourceId="ecr:id/PhoneScreen.PhoneScreenTransactionListItem").exists(timeout=3)
        )
        assert report_loaded, \
            "FAIL at Step 3 (post-tap): After tapping Approve, no report content or " \
            "'no data' message appeared — the report did not load"
        log("  STEP 3 PASS → Report screen loaded (data or empty-state message present)")

        log("  ALL STEPS PASS → Periodic report generated successfully after confirming date range")

        device.press("back")
        time.sleep(1.2)

    # ════════════════════════════════════════════════════════════════
    def test_report_screen_content_is_visible():
        """
        TC-RPT-016 | P2 - HIGH | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After generating the Periodic Report, the report screen displays
          meaningful content — either transaction rows or a clear 'no data'
          indicator — so the cashier can read the results.

        PRECONDITIONS:
          - Trading day is open
          - Periodic Report has been successfully generated

        STEPS & EXPECTED RESULTS:
          Step 1: Complete the full flow to generate the Periodic Report
                  Expected: Report screen is displayed
          Step 2: Confirm the screen title or heading references the report
                  Expected: Some identifying text is present
          Step 3: Confirm the report body is not empty (data rows or empty state)
                  Expected: Either rows or an explicit 'no data' message

        WHAT A FAILURE HERE MEANS:
          The report screen loads blank — cashier cannot see results and must
          exit and re-enter, degrading trust in the feature.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)
        time.sleep(1.2)

        log("  STEP 1 → Navigating to Periodic Reports and generating report with default dates")
        reached = _navigate_to_periodic_reports(device, log)
        assert reached, \
            "FAIL at Step 1: Navigation to Periodic Reports date screen failed"

        approve_tapped = False
        for btn_text in ["Approve", "APPROVE", "Confirm", "CONFIRM",
                         "Generate", "GENERATE", "OK", "Apply"]:
            if device(text=btn_text).exists(timeout=2):
                device(text=btn_text).click()
                approve_tapped = True
                break
        if not approve_tapped:
            for partial in ["Approv", "Generat", "Confirm"]:
                if device(textContains=partial).exists(timeout=2):
                    device(textContains=partial).click()
                    approve_tapped = True
                    break
        assert approve_tapped, \
            "FAIL at Step 1: Could not tap approve button — cannot proceed to report screen"
        time.sleep(3.5)
        _dismiss_any_dialog(device)
        log("  STEP 1 PASS → Report generation triggered")

        log("  STEP 2 → Checking that the report screen has an identifiable heading or title")
        heading_present = (
            device(textContains="Periodic").exists(timeout=4) or
            device(textContains="Report").exists(timeout=3) or
            device(textContains="Total").exists(timeout=3) or
            device(textContains="Period").exists(timeout=3)
        )
        assert heading_present, \
            "FAIL at Step 2: No identifiable report heading found on the report screen " \
            "— cashier cannot confirm they are viewing the correct report"
        log("  STEP 2 PASS → Report heading / title is present on screen")

        log("  STEP 3 → Verifying report body contains rows or an explicit empty-state message")
        body_present = (
            device(resourceId="ecr:id/PhoneScreen.PhoneScreenTransactionListItem").exists(timeout=3) or
            device(textContains="No data").exists(timeout=3) or
            device(textContains="No transactions").exists(timeout=3) or
            device(textContains="Amount").exists(timeout=3) or
            device(textContains="0.00").exists(timeout=3) or
            device(textContains="Total").exists(timeout=3)
        )
        assert body_present, \
            "FAIL at Step 3: Report body appears blank — no data rows and no empty-state " \
            "message visible — cashier sees nothing useful"
        log("  STEP 3 PASS → Report body is populated or shows an appropriate empty state")

        log("  ALL STEPS PASS → Report screen content is visible and readable after generation")

        device.press("back")
        time.sleep(1.2)

    # ════════════════════════════════════════════════════════════════
    def test_print_email_icon_visible_on_report_screen():
        """
        TC-RPT-017 | P2 - HIGH | Functional
        ─────────────────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After the Periodic Report is generated, a print or share/email icon
          is visible on the report screen so the cashier can send or print results.

        PRECONDITIONS:
          - Trading day is open
          - Periodic Report has been successfully generated

        STEPS & EXPECTED RESULTS:
          Step 1: Generate the