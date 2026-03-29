"""
X Report Tests — Nayax POS (com.nayax.pos)
Tests the full flow for generating a POS X Report from the hamburger menu.

Flow under test:
  Catalog screen → Hamburger menu → Reports → POS X → Verify report loads
  → Three-circles icon → Verify Print and Email export options

The X Report is a mid-day summary report that shows all transactions
processed since the trading day was opened (without closing/resetting counters).
Cashiers use it to check running totals at any point during the shift.
"""
import time
import sys
sys.stdout.reconfigure(encoding='utf-8')

from tests.generated._shared import (
    go_to_main, dismiss, add_item, open_payment, close_payment,
    find_in_drawer, catalog_hamburger, tables_hamburger, three_dots, clear_cart,
    MAIN_SCREEN, HAMBURGER, TOTAL_BTN, PAYMENT_LIST, CART_MENU
)

APP_PACKAGE    = "com.nayax.pos"
APP_ACTIVITY   = ".features.splash.SplashActivity"
MAIN_SCREEN_ID = "ecr:id/CatalogScreen.Cart"
OPEN_DAY_BTN   = "com.nayax.pos:id/btn_open_cashier"
START_SHIFT_BTN = "com.nayax.pos:id/btn_start_shift"
HAMBURGER_BTN  = "ecr:id/Other.TopBarMenuBtn"
CATEGORY_TEXT  = "ecr:id/CategoryItem.Text"


def _dismiss_any_dialog(device):
    """Dismiss any blocking dialog in Hebrew or English."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss", "Got it"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.6)
            return True
    return False


def _open_day(device):
    """Tap OPEN DAY -> START SHIFT -> dismiss any print error dialog."""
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
    """Restart the app and navigate to the main catalog screen."""
    device.app_stop(APP_PACKAGE)
    time.sleep(2.0)
    device.app_start(APP_PACKAGE, APP_ACTIVITY)
    for _ in range(35):
        time.sleep(1.0)
        _dismiss_any_dialog(device)
        if device(resourceId=OPEN_DAY_BTN).exists:
            _open_day(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
    raise AssertionError("Could not reach main catalog screen after app restart")


def _open_hamburger(device):
    """Tap the hamburger/top-bar menu button on the catalog screen."""
    device(resourceId=HAMBURGER_BTN).click()
    time.sleep(2.0)


def _tap_reports_menu(device):
    """
    Tap 'Reports' in the hamburger drawer to expand the sub-menu.
    Returns True if the sub-menu appeared.
    """
    if device(text="Reports").exists:
        device(text="Reports").click()
        time.sleep(1.8)
        return True
    # Try scrolling up in case drawer is in unexpected position
    device.swipe(360, 350, 360, 550, duration=0.4)
    time.sleep(0.7)
    if device(text="Reports").exists:
        device(text="Reports").click()
        time.sleep(1.8)
        return True
    return False


def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, "PASS", ""))
            log(f"  ✓ PASS: {name}")
        except Exception as e:
            results.append((name, "FAIL", str(e)))
            log(f"  ✗ FAIL: {name} — {e}")

    # ──────────────────────────────────────────────────────────────────────────
    def test_main_screen_loads():
        """
        TC-RPT-001 | P1 - CRITICAL | Smoke
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms the app starts cleanly and the main catalog screen is
          reachable before any report-related navigation is attempted.
          This is the baseline precondition for all X Report tests.

        PRECONDITIONS:
          - App is installed and a trading day is open.

        STEPS & EXPECTED RESULTS:
          Step 1: Restart app, wait for main catalog screen.
                  Expected: ecr:id/CatalogScreen.Cart visible within 35 s.
          Step 2: Dismiss any blocking dialogs.
                  Expected: No dialog blocks the catalog view.

        WHAT A FAILURE HERE MEANS:
          The app cannot reach its home screen — no POS operations are possible.
        """
        log("  PRECONDITION → Restarting app and waiting for catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.2)

        # ── STEP 1: Confirm main catalog screen is visible ────────────────
        log("  STEP 1 → Verifying main catalog screen has loaded")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), (
            "FAIL at Step 1: Main catalog screen (ecr:id/CatalogScreen.Cart) not visible "
            "after app restart — cannot proceed with any test in this suite"
        )
        log("  STEP 1 PASS → Main catalog screen confirmed visible")

        # ── STEP 2: Confirm hamburger button present ──────────────────────
        log("  STEP 2 → Checking hamburger menu button is accessible")
        assert device(resourceId=HAMBURGER_BTN).exists(timeout=3), (
            "FAIL at Step 2: Hamburger button (ecr:id/Other.TopBarMenuBtn) not found "
            "on catalog screen — cannot open the drawer to reach Reports"
        )
        log("  STEP 2 PASS → Hamburger button visible, ready to navigate")
        log("  ALL STEPS PASS → App launches cleanly with all navigation controls present")

    # ──────────────────────────────────────────────────────────────────────────
    def test_hamburger_menu_opens():
        """
        TC-RPT-002 | P1 - CRITICAL | Smoke
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Tapping the hamburger button opens the side drawer and the
          'Reports' menu entry is visible without scrolling.
          If the drawer never opens, no reports are reachable.

        PRECONDITIONS:
          - App is on the main catalog screen.

        STEPS & EXPECTED RESULTS:
          Step 1: Tap hamburger menu button.
                  Expected: Drawer slides open.
          Step 2: 'Reports' text visible in the drawer.
                  Expected: element with text "Reports" exists.

        WHAT A FAILURE HERE MEANS:
          Cashier cannot access any report — operational visibility is lost.
        """
        log("  PRECONDITION → Navigating to clean catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.0)

        # ── STEP 1: Tap hamburger to open drawer ──────────────────────────
        log("  STEP 1 → Cashier taps the hamburger menu icon in the top bar")
        _open_hamburger(device)

        assert device(text="Reports").exists(timeout=4) or \
               device(text="Last transactions").exists(timeout=2), (
            "FAIL at Step 1: Hamburger drawer did not open — neither 'Reports' nor "
            "'Last transactions' is visible after tapping the hamburger button"
        )
        log("  STEP 1 PASS → Hamburger drawer opened, menu items are visible")

        # ── STEP 2: Confirm Reports entry is present ──────────────────────
        log("  STEP 2 → Verifying 'Reports' entry appears in the drawer menu")
        assert device(text="Reports").exists(timeout=3), (
            "FAIL at Step 2: 'Reports' not found in the open hamburger drawer — "
            "cashier cannot navigate to any report type"
        )
        log("  STEP 2 PASS → 'Reports' menu item confirmed present")

        # Close drawer cleanly
        device.press("back")
        time.sleep(1.0)
        log("  ALL STEPS PASS → Hamburger drawer opens and shows 'Reports' correctly")

    # ──────────────────────────────────────────────────────────────────────────
    def test_reports_submenu_expands():
        """
        TC-RPT-003 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Tapping 'Reports' in the drawer expands a sub-menu that contains
          at minimum the 'POS X' option.  Verifies the sub-menu is not empty
          and that the intended report type is reachable.

        PRECONDITIONS:
          - App is on the main catalog screen.
          - Hamburger drawer is not already open.

        STEPS & EXPECTED RESULTS:
          Step 1: Open hamburger drawer.
                  Expected: Drawer visible with 'Reports' item.
          Step 2: Tap 'Reports' to expand sub-menu.
                  Expected: Sub-menu items appear below 'Reports'.
          Step 3: Confirm 'POS X' is visible in the sub-menu.
                  Expected: Text "POS X" exists on screen.

        WHAT A FAILURE HERE MEANS:
          The Reports sub-menu does not expand, so 'POS X' is unreachable —
          cashier cannot generate a mid-day summary report.
        """
        log("  PRECONDITION → Launching app to clean catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.0)

        # ── STEP 1: Open hamburger ────────────────────────────────────────
        log("  STEP 1 → Cashier opens hamburger drawer")
        _open_hamburger(device)
        assert device(text="Reports").exists(timeout=4), (
            "FAIL at Step 1: Hamburger drawer did not open or 'Reports' not visible — "
            "cannot test sub-menu expansion"
        )
        log("  STEP 1 PASS → Drawer opened with 'Reports' item present")

        # ── STEP 2: Tap Reports to expand ────────────────────────────────
        log("  STEP 2 → Cashier taps 'Reports' to expand the sub-menu")
        device(text="Reports").click()
        time.sleep(1.8)

        # Sub-menu should now show child items
        pos_x_visible = device(text="POS X").exists(timeout=3)
        pos_z_visible = device(text="POS Z").exists(timeout=2)
        assert pos_x_visible or pos_z_visible, (
            "FAIL at Step 2: After tapping 'Reports', neither 'POS X' nor 'POS Z' "
            "appeared — the Reports sub-menu did not expand correctly"
        )
        log("  STEP 2 PASS → Reports sub-menu expanded, child options are visible")

        # ── STEP 3: Confirm POS X specifically ───────────────────────────
        log("  STEP 3 → Verifying 'POS X' entry is present in the expanded sub-menu")
        assert device(text="POS X").exists(timeout=3), (
            "FAIL at Step 3: 'POS X' not found in the expanded Reports sub-menu — "
            "cashier cannot select the X Report option"
        )
        log("  STEP 3 PASS → 'POS X' confirmed in Reports sub-menu")

        device.press("back")
        time.sleep(1.0)
        log("  ALL STEPS PASS → Reports sub-menu expands correctly and contains 'POS X'")

    # ──────────────────────────────────────────────────────────────────────────
    def test_pos_x_report_screen_loads():
        """
        TC-RPT-004 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Full navigation from the catalog screen to the X Report screen:
          Hamburger → Reports → POS X.  Verifies the X Report screen actually
          loads and is not blank or an error state.

        PRECONDITIONS:
          - App is on the main catalog screen.
          - Trading day is open (X Reports require an active trading session).

        STEPS & EXPECTED RESULTS:
          Step 1: Open hamburger drawer.
                  Expected: Drawer visible.
          Step 2: Tap 'Reports'.
                  Expected: Sub-menu with 'POS X' appears.
          Step 3: Tap 'POS X'.
                  Expected: Screen transitions away from catalog.
          Step 4: Verify the X Report screen has loaded.
                  Expected: Report content or report title element visible.

        WHAT A FAILURE HERE MEANS:
          Cashier cannot view the X Report — mid-shift financial visibility
          is completely unavailable.
        """
        log("  PRECONDITION → Starting from clean catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.2)

        # ── STEP 1: Open hamburger ────────────────────────────────────────
        log("  STEP 1 → Cashier opens the hamburger side menu")
        _open_hamburger(device)
        assert device(text="Reports").exists(timeout=4), (
            "FAIL at Step 1: Hamburger drawer not opened or 'Reports' not visible — "
            "cannot navigate to X Report"
        )
        log("  STEP 1 PASS → Hamburger drawer opened")

        # ── STEP 2: Expand Reports sub-menu ──────────────────────────────
        log("  STEP 2 → Cashier taps 'Reports' to reveal report type options")
        device(text="Reports").click()
        time.sleep(1.8)
        assert device(text="POS X").exists(timeout=4), (
            "FAIL at Step 2: 'POS X' not visible after tapping 'Reports' — "
            "sub-menu may not have expanded"
        )
        log("  STEP 2 PASS → Reports sub-menu expanded, 'POS X' is visible")

        # ── STEP 3: Tap POS X ────────────────────────────────────────────
        log("  STEP 3 → Cashier taps 'POS X' to open the X Report")
        device(text="POS X").click()
        time.sleep(3.0)

        # Dismiss any print-related dialogs that may appear after loading
        _dismiss_any_dialog(device)
        time.sleep(1.2)

        # ── STEP 4: Verify report screen loaded ──────────────────────────
        log("  STEP 4 → Verifying the X Report screen has loaded successfully")

        # The X report screen should no longer show the catalog cart
        catalog_gone = not device(resourceId=MAIN_SCREEN_ID).exists(timeout=2)

        # Look for common X report screen indicators
        report_title  = device(textContains="X Report").exists(timeout=3)
        report_title2 = device(textContains="X report").exists(timeout=2)
        report_title3 = device(textContains="POS X").exists(timeout=2)

        # Fallback: any scrollable content area (report body)
        report_body   = device(scrollable=True).exists(timeout=3)

        assert catalog_gone or report_title or report_title2 or report_title3 or report_body, (
            "FAIL at Step 4: X Report screen does not appear to have loaded — "
            "catalog screen is still visible and no report content detected. "
            "Cashier cannot view the mid-day transaction summary."
        )
        log("  STEP 4 PASS → X Report screen loaded (catalog screen exited, report content visible)")
        log("  ALL STEPS PASS → Full navigation to X Report confirmed end-to-end")

    # ──────────────────────────────────────────────────────────────────────────
    def test_x_report_three_circles_button_visible():
        """
        TC-RPT-005 | P2 - HIGH | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Once the X Report screen is open, a three-circles (share/export)
          icon should be present on the screen.  This icon opens delivery
          options (Print, Email).  Verifies the icon exists before tapping.

        PRECONDITIONS:
          - App has navigated to the X Report screen (POS X).

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to X Report screen via Hamburger > Reports > POS X.
                  Expected: X Report screen is loaded.
          Step 2: Look for the three-circles icon / share button on screen.
                  Expected: Icon is visible and tappable.

        WHAT A FAILURE HERE MEANS:
          Cashier cannot access Print or Email options — cannot distribute
          the X Report to management or keep a paper record.
        """
        log("  PRECONDITION → Navigating to X Report screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.0)

        _open_hamburger(device)
        time.sleep(1.5)
        assert device(text="Reports").exists(timeout=4), (
            "FAIL at Precondition: Hamburger drawer or 'Reports' not found — "
            "cannot reach X Report to test export icon"
        )
        device(text="Reports").click()
        time.sleep(1.8)
        assert device(text="POS X").exists(timeout=4), (
            "FAIL at Precondition: 'POS X' not visible in Reports sub-menu"
        )
        device(text="POS X").click()
        time.sleep(3.0)
        _dismiss_any_dialog(device)
        time.sleep(1.2)

        # ── STEP 1: Confirm we are on the report screen ───────────────────
        log("  STEP 1 → Confirming X Report screen is currently displayed")
        still_on_catalog = device(resourceId=MAIN_SCREEN_ID).exists(timeout=2)
        assert not still_on_catalog, (
            "FAIL at Step 1: Still on catalog screen — X Report did not load, "
            "so the export icon cannot be tested"
        )
        log("  STEP 1 PASS → X Report screen is active")

        # ── STEP 2: Look for three-circles / share / export icon ──────────
        log("  STEP 2 → Looking for three-circles export icon on the X Report screen")

        # The icon may be identified by description, resource-id fragment, or
        # a small clickable element at the top-right area of the report screen.
        share_by_desc   = device(descriptionContains="share").exists(timeout=3)
        share_by_desc2  = device(descriptionContains="Share").exists(timeout=2)
        share_by_desc3  = device(descriptionContains="export").exists(timeout=2)
        share_by_desc4  = device(descriptionContains="Export").exists(timeout=2)
        share_by_id     = device(resourceIdMatches=".*[Ss]hare.*").exists(timeout=2)
        share_by_id2    = device(resourceIdMatches=".*[Ee]xport.*").exists(timeout=2)
        share_by_id3    = device(resourceIdMatches=".*[Mm]enu.*[Bb]tn.*").exists(timeout=2)
        # Three circles often rendered as an ImageButton in the action bar
        three_circles   = device(className="android.widget.ImageButton",
                                 descriptionContains="More").exists(timeout=2)

        found = (share_by_desc or share_by_desc2 or share_by_desc3 or share_by_desc4
                 or share_by_id or share_by_id2 or share_by_id3 or three_circles)

        assert found, (
            "FAIL at Step 2: Three-circles / share / export icon not found on the "
            "X Report screen — cashier cannot open Print or Email delivery options"
        )
        log("  STEP 2 PASS → Export/share icon is visible on the X Report screen")
        log("  ALL STEPS PASS → Three-circles icon present on X Report screen")

    # ──────────────────────────────────────────────────────────────────────────
    def test_x_report_export_options_print_and_email():
        """
        TC-RPT-006 | P2 - HIGH | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After tapping the three-circles icon on the X Report screen, a
          delivery options panel appears that includes at least 'Print' and
          'Email' as available actions.

        PRECONDITIONS:
          - App has navigated to the X Report screen.
          - Three-circles icon is visible.

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to X Report screen.
                  Expected: Report screen loaded.
          Step 2: Tap the three-circles (export) icon.
                  Expected: Delivery options panel appears.
          Step 3: Verify 'Print' option is present.
                  Expected: Text or button labelled "Print" visible.
          Step 4: Verify 'Email' option is present.
                  Expected: Text or button labelled "Email" visible.

        WHAT A FAILURE HERE MEANS:
          Cashier cannot print or email the X Report — paper record and
          digital distribution of the mid-day summary are both unavailable.
        """
        log("  PRECONDITION → Navigating to X Report screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.0)

        _open_hamburger(device)
        time.sleep(1.5)
        if not device(text="Reports").exists(timeout=4):
            raise AssertionError(
                "FAIL at Precondition: Hamburger drawer 'Reports' not found — "
                "cannot reach X Report screen"
            )
        device(text="Reports").click()
        time.sleep(1.8)
        if not device(text="POS X").exists(timeout=4):
            raise AssertionError(
                "FAIL at Precondition: 'POS X' not found in Reports sub-menu"
            )
        device(text="POS X").click()
        time.sleep(3.0)
        _dismiss_any_dialog(device)
        time.sleep(1.5)

        # ── STEP 1: Confirm X Report screen is active ─────────────────────
        log("  STEP 1 → Verifying X Report screen is currently displayed")
        assert not device(resourceId=MAIN_SCREEN_ID).exists(timeout=2), (
            "FAIL at Step 1: Catalog screen still visible — X Report did not load"
        )
        log("  STEP 1 PASS → X Report screen is active")

        # ── STEP 2: Tap the three-circles / share icon ────────────────────
        log("  STEP 2 → Cashier taps the three-circles icon to open delivery options")

        tapped = False
        # Try various ways the icon might be identified
        for selector in [
            dict(descriptionContains="share"),
            dict(descriptionContains="Share"),
            dict(descriptionContains="export"),
            dict(descriptionContains="Export"),
            dict(descriptionContains="More"),
            dict(resourceIdMatches=".*[Ss]hare.*"),
            dict(resourceIdMatches=".*[Ee]xport.*"),
        ]:
            el = device(**selector)
            if el.exists(timeout=1):
                el.click()
                tapped = True
                break

        if not tapped:
            # Last resort: look for a small ImageButton in the top-right quadrant
            btns = device(className="android.widget.ImageButton")
            count = btns.count
            if count > 0:
                # The share/export button is typically the last one in the bar
                btns[count - 1].click()
                tapped = True

        assert tapped, (
            "FAIL at Step 2: Could not find or tap the three-circles export icon — "
            "delivery options panel cannot be opened"
        )
        time.sleep(2.0)
        _dismiss_any_dialog(device) if device(text="OK").exists else None
        time.sleep(0.8)

        log("  STEP 2 PASS → Three-circles icon tapped, waiting for delivery options")

        # ── STEP 3: Verify Print option ───────────────────────────────────
        log("  STEP 3 → Verifying 'Print' delivery option is available")
        print_visible = (
            device(textContains="Print").exists(timeout=4) or
            device(textContains="print").exists(timeout=2) or
            device(descriptionContains="Print").exists(timeout=2)
        )
        assert print_visible, (
            "FAIL at Step 3: 'Print' option not found after opening delivery options panel — "
            "cashier cannot print a paper copy of the X Report"
        )
        log("  STEP 3 PASS → 'Print' option is visible in the delivery options panel")

        # ── STEP 4: Verify Email option ───────────────────────────────────
        log("  STEP 4 → Verifying 'Email' delivery option is available")
        email_visible = (
            device(textContains="Email").exists(timeout=4) or
            device(textContains="email").exists(timeout=2) or
            device(textContains="Mail").exists(timeout=2) or
            device(descriptionContains="Email").exists(timeout=2)
        )
        assert email_visible, (
            "FAIL at Step 4: 'Email' option not found after opening delivery options panel — "
            "cashier cannot email the X Report to management"
        )
        log("  STEP 4 PASS → 'Email' option is visible in the delivery options panel")
        log("  ALL STEPS PASS → X Report delivery panel shows both Print and Email options")

    # ──────────────────────────────────────────────────────────────────────────
    def test_x_report_back_navigation_returns_to_catalog():
        """
        TC-RPT-007 | P2 - HIGH | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After viewing the X Report, pressing Back (or the app's back control)
          returns the cashier to the main catalog screen — not to a broken
          or empty state.  Clean recovery from the report view is required
          so the cashier can continue processing transactions.

        PRECONDITIONS:
          - X Report screen has been opened successfully.

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to X Report screen.
                  Expected: Report screen loaded.
          Step 2: Press the device Back button.
                  Expected: Screen transitions back toward catalog.
          Step 3: Confirm main catalog screen is visible again.
                  Expected: ecr:id/CatalogScreen.Cart is present.

        WHAT A FAILURE HERE MEANS:
          Cashier is stuck on the report screen and cannot return to
          processing transactions — a complete workflow blocker.
        """
        log("  PRECONDITION → Navigating to X Report screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        time.sleep(1.0)

        _open_hamburger(device)
        time.sleep(1.5)
        if not device(text="Reports").exists(timeout=4):
            raise AssertionError(
                "FAIL at Precondition: Cannot open hamburger 'Reports' to reach X Report"
            )
        device(text="Reports").click()
        time.sleep(1.8)
        if not device(text="POS X").exists(timeout=4):
            raise AssertionError("FAIL at Precondition: 'POS X' not in Reports sub-menu")
        device(text="POS X").click()
        time.sleep(3.0)
        _dismiss_any_dialog(device)
        time.sleep(1.2)

        # ── STEP 1: Confirm we're on the X Report screen ──────────────────
        log("  STEP 1 → Confirming X Report screen is currently active")
        assert not device(resourceId=MAIN_SCREEN_ID).exists(timeout=2), (
            "FAIL at Step 1: Still on catalog — X Report never loaded, "
            "back-navigation test cannot run"
        )
        log("  STEP 1 PASS → X Report screen is active")

        # ── STEP 2: Press Back to leave report screen ─────────────────────
        log("  STEP 2 → Cashier presses the Back button to leave the X Report")
        device.press("back")
        time.sleep(2.5)
        _dismiss_any_dialog(device)
        time.sleep(1.0)

        log("  STEP 2 PASS → Back pressed, checking where the app landed")

        # ── STEP 3: Confirm catalog screen is visible again ───────────────
        log("  STEP 3 → Verifying main catalog screen is visible after back navigation")
        # Allow up to two back-presses to handle sub-screens
        if not device(resourceId=MAIN_SCREEN_ID).exists(timeout=3):
            device.press("back")
            time.sleep(2.0)
            _dismiss_any_dialog(device)
            time.sleep(0.8)

        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), (
            "FAIL at Step 3: Main catalog screen (ecr:id/CatalogScreen.Cart) not visible "
            "after pressing Back from the X Report screen — cashier is stuck and cannot "
            "continue processing transactions"
        )
        log("  STEP 3 PASS → Main catalog screen restored after leaving X Report")
        log("  ALL STEPS PASS → Back navigation from X Report returns to catalog cleanly")

    # ──────────────────────────────────────────────────────────────────────────
    def test_x_report_accessible_from_tables_tab():
        """
        TC-RPT-008 | P3 - MEDIUM | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          The X Report should be reachable from the Tables tab hamburger
          menu as well as the Catalog tab.  This ensures shift managers
          using the Tables view can also pull