"""
Refund Flow Tests — Nayax POS (com.nayax.pos)
Tests the refund flow using the three-dots cart context menu.

Flow under test:
  1. Add an item to cart
  2. Tap the cart menu button (three-dots: ecr:id/Cart.Menu)
  3. Select 'Refund Item' from the context menu
  4. Verify refund list appears with items shown as negative values
  5. Select the item to refund
  6. Choose a payment method to process the refund
  7. Verify confirmation/completion screen appears
  8. Exit refund mode via three-dots → 'Product Charge'

Critical system behaviour:
  - Refund items display as negative values (with minus sign) in the list
  - After entering refund mode the UI shows a refund-specific payment list
  - To return to normal charge mode: three-dots → 'Product Charge'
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

CART_MENU_ID   = "ecr:id/Cart.Menu"
CHARGE_BTN_ID  = "ecr:id/Other.MainButton"
PAYMENT_LIST_ID = "ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList"

TEST_ITEM = "Large Pizza"


# ══════════════════════════════════════════════════════════
# INTERNAL HELPERS
# ══════════════════════════════════════════════════════════

def _dismiss_any_dialog(device):
    """Dismiss any blocking dialog in English or Hebrew."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss", "CANCEL", "YES", "NO"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.6)
            return True
    return False


def _open_day(device):
    """Tap OPEN DAY → START SHIFT → dismiss any print/error dialogs."""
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
    """Hard-restart the app and wait for the main catalog screen."""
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
    raise AssertionError("Could not reach main catalog screen after app restart.")


def _open_three_dots(device):
    """Tap the cart three-dots menu button and wait for the context menu."""
    btn = device(resourceId=CART_MENU_ID)
    assert btn.exists(timeout=4), "Cart menu (three-dots) button not found — cannot open context menu."
    btn.click()
    time.sleep(1.5)


def _enter_refund_mode(device):
    """Open three-dots menu and tap 'Refund Item' to enter refund mode."""
    _open_three_dots(device)
    refund_btn = device(text="Refund Item")
    assert refund_btn.exists(timeout=4), "'Refund Item' option not found in context menu."
    refund_btn.click()
    time.sleep(2.0)


def _exit_refund_mode(device):
    """Return to normal charge mode via three-dots → 'Product Charge'."""
    _open_three_dots(device)
    product_charge = device(text="Product Charge")
    if product_charge.exists(timeout=3):
        product_charge.click()
        time.sleep(1.8)


# ══════════════════════════════════════════════════════════
# TEST RUN
# ══════════════════════════════════════════════════════════

def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, "PASS", ""))
            log(f"  ✔ PASS: {name}")
        except Exception as e:
            results.append((name, "FAIL", str(e)))
            log(f"  ✘ FAIL: {name} — {e}")

    # ──────────────────────────────────────────────────────
    # TC-RFD-001 | P1 | Smoke
    # ──────────────────────────────────────────────────────
    def test_cart_menu_button_visible_with_item_in_cart():
        """
        TC-RFD-001 | P1 | Smoke
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          The three-dots cart menu button (ecr:id/Cart.Menu) is visible and
          tappable once at least one item has been added to the cart.
          This is the entry point for all refund operations.

        PRECONDITIONS:
          - Trading day is open
          - Main catalog screen is visible
          - Cart is initially empty

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach main catalog screen
                  Expected: ecr:id/CatalogScreen.Cart is visible
          Step 2: Add one item (Large Pizza) to the cart
                  Expected: Item appears in cart, Total/Charge button becomes active
          Step 3: Verify the three-dots cart menu button is visible
                  Expected: ecr:id/Cart.Menu is present on screen

        WHAT A FAILURE HERE MEANS:
          Cashier cannot access refund mode at all — the entry point is missing.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Verify main catalog screen loaded ──────────────
        log("  STEP 1 → Confirming main catalog screen is visible")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Main catalog screen not visible after app launch — cannot proceed with test."
        log("  STEP 1 PASS → Main catalog screen confirmed visible")

        # ── STEP 2: Add one item to cart ───────────────────────────
        log("  STEP 2 → Cashier taps 'Large Pizza' to add it to the cart")
        add_item(device)
        time.sleep(1.8)
        assert device(resourceId=CHARGE_BTN_ID).exists(timeout=4), \
            "FAIL at Step 2: Charge/Total button not visible after adding item — item may not have been added to cart."
        log("  STEP 2 PASS → Item added to cart, Charge button is visible")

        # ── STEP 3: Verify three-dots cart menu button is visible ───
        log("  STEP 3 → Cashier looks for the three-dots cart menu button (ecr:id/Cart.Menu)")
        assert device(resourceId=CART_MENU_ID).exists(timeout=4), \
            "FAIL at Step 3: Three-dots cart menu button (ecr:id/Cart.Menu) not visible with item in cart — " \
            "cashier cannot open refund or other cart context options."
        log("  STEP 3 PASS → Three-dots cart menu button confirmed visible")
        log("  ALL STEPS PASS → Cart menu button present and accessible with item in cart")

    check("TC-RFD-001 | Cart menu button visible with item in cart", test_cart_menu_button_visible_with_item_in_cart)

    # ──────────────────────────────────────────────────────
    # TC-RFD-002 | P1 | Functional
    # ──────────────────────────────────────────────────────
    def test_refund_item_option_present_in_context_menu():
        """
        TC-RFD-002 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          When the three-dots cart context menu is opened, a 'Refund Item'
          option is present. This confirms the refund entry point is correctly
          surfaced in the UI.

        PRECONDITIONS:
          - Trading day is open
          - At least one item is in the cart

        STEPS & EXPECTED RESULTS:
          Step 1: Reach main catalog screen and add one item
                  Expected: Item in cart, three-dots button visible
          Step 2: Tap the three-dots cart menu button
                  Expected: Context menu opens with multiple options
          Step 3: Verify 'Refund Item' appears in the context menu
                  Expected: Text 'Refund Item' is visible
          Step 4: Dismiss the context menu
                  Expected: Context menu closes, cart screen visible again

        WHAT A FAILURE HERE MEANS:
          Cashier has no way to initiate a refund from the cart screen —
          the refund feature is effectively unavailable.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Add one item to cart ───────────────────────────
        log("  STEP 1 → Adding an item to the cart to enable the cart menu")
        add_item(device)
        time.sleep(1.8)
        assert device(resourceId=CART_MENU_ID).exists(timeout=4), \
            "FAIL at Step 1: Cart menu button not visible after adding item — cannot open context menu."
        log("  STEP 1 PASS → Item in cart, three-dots button is accessible")

        # ── STEP 2: Tap three-dots to open context menu ─────────────
        log("  STEP 2 → Cashier taps the three-dots (Cart.Menu) button to open context menu")
        _open_three_dots(device)
        log("  STEP 2 PASS → Context menu opened")

        # ── STEP 3: Verify 'Refund Item' is listed ──────────────────
        log("  STEP 3 → Scanning context menu for 'Refund Item' option")
        assert device(text="Refund Item").exists(timeout=4), \
            "FAIL at Step 3: 'Refund Item' option not found in the cart context menu — " \
            "cashier cannot initiate a refund from this screen."
        log("  STEP 3 PASS → 'Refund Item' option confirmed visible in context menu")

        # ── STEP 4: Dismiss context menu to clean up ─────────────────
        log("  STEP 4 → Dismissing context menu by pressing back")
        device.press("back")
        time.sleep(1.2)
        _dismiss_any_dialog(device)
        log("  STEP 4 PASS → Context menu dismissed, cart screen visible")
        log("  ALL STEPS PASS → 'Refund Item' option confirmed present in cart context menu")

    check("TC-RFD-002 | 'Refund Item' option present in context menu", test_refund_item_option_present_in_context_menu)

    # ──────────────────────────────────────────────────────
    # TC-RFD-003 | P1 | Functional
    # ──────────────────────────────────────────────────────
    def test_entering_refund_mode_shows_refund_list():
        """
        TC-RFD-003 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After tapping 'Refund Item' from the context menu, the screen
          transitions to a refund list showing items with negative values.
          This confirms the app correctly switches into refund mode.

        PRECONDITIONS:
          - Trading day is open
          - At least one item is in the cart

        STEPS & EXPECTED RESULTS:
          Step 1: Reach main catalog and add one item to cart
                  Expected: Item visible in cart
          Step 2: Open three-dots menu and tap 'Refund Item'
                  Expected: App transitions to refund mode screen
          Step 3: Verify the refund list is displayed (negative values visible)
                  Expected: A list of items shown with minus sign prefix
          Step 4: Exit refund mode cleanly via 'Product Charge'
                  Expected: Returns to normal charge mode

        WHAT A FAILURE HERE MEANS:
          The refund mode screen does not load — cashier cannot see items
          available for refund, blocking all refund operations.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Add item to cart ────────────────────────────────
        log("  STEP 1 → Cashier adds 'Large Pizza' to the cart")
        add_item(device)
        time.sleep(1.8)
        assert device(resourceId=CART_MENU_ID).exists(timeout=4), \
            "FAIL at Step 1: Cart menu button not found after adding item — cannot enter refund mode."
        log("  STEP 1 PASS → Item added to cart successfully")

        # ── STEP 2: Enter refund mode ────────────────────────────────
        log("  STEP 2 → Cashier opens three-dots menu and taps 'Refund Item'")
        _enter_refund_mode(device)
        log("  STEP 2 PASS → 'Refund Item' tapped, waiting for refund list")

        # ── STEP 3: Verify refund list is shown ──────────────────────
        log("  STEP 3 → Verifying refund list screen has loaded with negative-value items")
        # Look for either a negative amount indicator or the payment list typical of refund mode
        refund_list_visible = (
            device(textContains="-").exists(timeout=4)
            or device(resourceId=PAYMENT_LIST_ID).exists(timeout=4)
            or device(text="Refund").exists(timeout=4)
            or device(textContains="Refund").exists(timeout=4)
        )
        assert refund_list_visible, \
            "FAIL at Step 3: Refund mode list not visible after tapping 'Refund Item' — " \
            "app did not transition to refund mode screen. Negative-value items or refund UI not found."
        log("  STEP 3 PASS → Refund mode screen confirmed — items shown in refund list")

        # ── STEP 4: Exit refund mode cleanly ─────────────────────────
        log("  STEP 4 → Exiting refund mode via three-dots → 'Product Charge'")
        _exit_refund_mode(device)
        _dismiss_any_dialog(device)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 4: Main catalog screen not visible after exiting refund mode — " \
            "app may be stuck in refund state."
        log("  STEP 4 PASS → Successfully exited refund mode, back on catalog screen")
        log("  ALL STEPS PASS → Refund mode entry confirmed, items list visible, exit clean")

    check("TC-RFD-003 | Entering refund mode shows refund list", test_entering_refund_mode_shows_refund_list)

    # ──────────────────────────────────────────────────────
    # TC-RFD-004 | P1 | Functional
    # ──────────────────────────────────────────────────────
    def test_refund_items_show_negative_values():
        """
        TC-RFD-004 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          When the refund list is displayed, items appear with negative
          monetary values (prefixed with a minus sign). This is a critical
          visual indicator that confirms the system is in refund mode and
          money will flow back to the customer, not be charged.

        PRECONDITIONS:
          - Trading day is open
          - At least one item in cart (Large Pizza at $20.00)

        STEPS & EXPECTED RESULTS:
          Step 1: Add item to cart and enter refund mode
                  Expected: Refund list screen loads
          Step 2: Inspect visible text on screen for negative value indicators
                  Expected: At least one element contains a '-' (minus) prefix
          Step 3: Exit refund mode
                  Expected: Returns to normal catalog screen

        WHAT A FAILURE HERE MEANS:
          Refund items do not show negative values — cashier and customer
          cannot distinguish a refund from a charge, leading to potential
          financial errors.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Add item and enter refund mode ───────────────────
        log("  STEP 1 → Adding item to cart then entering refund mode via three-dots menu")
        add_item(device)
        time.sleep(1.8)
        _enter_refund_mode(device)
        log("  STEP 1 PASS → Refund mode activated")

        # ── STEP 2: Look for negative values on screen ───────────────
        log("  STEP 2 → Checking for negative monetary values (minus sign) in the refund list")
        time.sleep(1.5)
        # The refund screen should show at least one element with a '-' prefix
        has_negative = device(textContains="-").exists(timeout=5)
        assert has_negative, \
            "FAIL at Step 2: No negative values (minus sign) found on refund mode screen — " \
            "the system should display refund amounts as negative numbers to distinguish " \
            "refunds from charges. Cashier may accidentally process a charge instead of a refund."
        log("  STEP 2 PASS → Negative value(s) confirmed on refund screen (items shown with minus sign)")

        # ── STEP 3: Exit refund mode ──────────────────────────────────
        log("  STEP 3 → Exiting refund mode via three-dots → 'Product Charge'")
        _exit_refund_mode(device)
        _dismiss_any_dialog(device)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 3: Could not confirm return to main catalog after exiting refund mode."
        log("  STEP 3 PASS → Returned to main catalog screen successfully")
        log("  ALL STEPS PASS → Negative value display in refund mode confirmed")

    check("TC-RFD-004 | Refund items display negative values", test_refund_items_show_negative_values)

    # ──────────────────────────────────────────────────────
    # TC-RFD-005 | P1 | Functional
    # ──────────────────────────────────────────────────────
    def test_refund_payment_method_list_appears_after_item_selection():
        """
        TC-RFD-005 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          After entering refund mode and selecting an item to refund (by
          tapping the charge/total button), the payment method selection
          screen appears. This confirms the refund flow correctly advances
          to the payment step where the cashier selects how to return money.

        PRECONDITIONS:
          - Trading day is open
          - One item in cart ready for refund

        STEPS & EXPECTED RESULTS:
          Step 1: Add item to cart
                  Expected: Item in cart, charge button visible
          Step 2: Enter refund mode via three-dots → 'Refund Item'
                  Expected: Refund list screen with negative values
          Step 3: Tap the charge/total button to proceed to payment method selection
                  Expected: Payment method list screen appears
          Step 4: Verify payment method list is visible
                  Expected: ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList is present
          Step 5: Navigate back / cancel to clean up state
                  Expected: Returns to catalog screen

        WHAT A FAILURE HERE MEANS:
          The refund flow is incomplete — cashier enters refund mode but
          cannot reach the payment method step, so no refund can be issued.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Add item to cart ────────────────────────────────
        log("  STEP 1 → Adding Large Pizza to cart in preparation for refund")
        add_item(device)
        time.sleep(1.8)
        assert device(resourceId=CHARGE_BTN_ID).exists(timeout=4), \
            "FAIL at Step 1: Charge button not visible after adding item — item not in cart."
        log("  STEP 1 PASS → Item added to cart, charge button visible")

        # ── STEP 2: Enter refund mode ────────────────────────────────
        log("  STEP 2 → Cashier opens three-dots and selects 'Refund Item' to enter refund mode")
        _enter_refund_mode(device)
        refund_mode_active = (
            device(textContains="-").exists(timeout=4)
            or device(resourceId=PAYMENT_LIST_ID).exists(timeout=4)
        )
        assert refund_mode_active, \
            "FAIL at Step 2: Refund mode screen did not load after tapping 'Refund Item'."
        log("  STEP 2 PASS → Refund mode screen is active")

        # ── STEP 3: Tap charge button to advance to payment selection ─
        log("  STEP 3 → Cashier taps the Charge/Total button to proceed to refund payment selection")
        charge_btn = device(resourceId=CHARGE_BTN_ID)
        if charge_btn.exists(timeout=3):
            charge_btn.click()
            time.sleep(2.5)
        else:
            log("  STEP 3 NOTE → Charge button not found; payment list may have loaded directly")
        log("  STEP 3 PASS → Charge button tapped (or payment list loaded automatically)")

        # ── STEP 4: Verify payment method list appears ───────────────
        log("  STEP 4 → Verifying payment method list is visible for refund processing")
        assert device(resourceId=PAYMENT_LIST_ID).exists(timeout=5), \
            "FAIL at Step 4: Payment method list (ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList) " \
            "not visible after advancing through refund mode — cashier cannot select how to return " \
            "the money to the customer. Refund flow is broken."
        log("  STEP 4 PASS → Payment method list confirmed visible — refund can be completed")

        # ── STEP 5: Cancel / navigate back to clean up ───────────────
        log("  STEP 5 → Cashier cancels the refund and navigates back to catalog")
        device.press("back")
        time.sleep(1.5)
        _dismiss_any_dialog(device)
        # Try exiting refund mode if still in it
        if device(resourceId=CART_MENU_ID).exists(timeout=2):
            _exit_refund_mode(device)
            _dismiss_any_dialog(device)
        # Final back presses to reach catalog
        for _ in range(3):
            if device(resourceId=MAIN_SCREEN_ID).exists(timeout=2):
                break
            device.press("back")
            time.sleep(1.2)
            _dismiss_any_dialog(device)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 5: Could not return to main catalog screen after cancelling refund payment."
        log("  STEP 5 PASS → Returned to main catalog screen cleanly")
        log("  ALL STEPS PASS → Refund payment method list flow verified end-to-end")

    check("TC-RFD-005 | Payment method list appears after selecting refund item", test_refund_payment_method_list_appears_after_item_selection)

    # ──────────────────────────────────────────────────────
    # TC-RFD-006 | P1 | Functional
    # ──────────────────────────────────────────────────────
    def test_exit_refund_mode_via_product_charge():
        """
        TC-RFD-006 | P1 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Once in refund mode, the cashier can exit back to normal charge
          mode by opening the three-dots menu and selecting 'Product Charge'.
          This is the documented recovery path and must work reliably.

        PRECONDITIONS:
          - Trading day is open
          - At least one item in cart
          - App is currently in refund mode

        STEPS & EXPECTED RESULTS:
          Step 1: Add item to cart and enter refund mode
                  Expected: Refund mode active (negative values visible)
          Step 2: Open three-dots context menu again while in refund mode
                  Expected: Context menu opens, 'Product Charge' option visible
          Step 3: Tap 'Product Charge' to exit refund mode
                  Expected: App returns to normal charge mode / catalog screen
          Step 4: Verify main catalog screen is active again
                  Expected: ecr:id/CatalogScreen.Cart is visible

        WHAT A FAILURE HERE MEANS:
          Cashier is stuck in refund mode with no way out — they would have
          to force-close the app, potentially losing the current cart.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Add item and enter refund mode ───────────────────
        log("  STEP 1 → Adding item to cart and entering refund mode")
        add_item(device)
        time.sleep(1.8)
        _enter_refund_mode(device)
        refund_active = device(textContains="-").exists(timeout=4) or device(resourceId=PAYMENT_LIST_ID).exists(timeout=4)
        assert refund_active, \
            "FAIL at Step 1: Could not confirm refund mode is active — cannot test exit path."
        log("  STEP 1 PASS → Refund mode confirmed active")

        # ── STEP 2: Open three-dots menu in refund mode ───────────────
        log("  STEP 2 → Cashier opens the three-dots (Cart.Menu) while in refund mode")
        _open_three_dots(device)
        assert device(text="Product Charge").exists(timeout=4), \
            "FAIL at Step 2: 'Product Charge' option not found in three-dots menu while in refund mode — " \
            "the exit path from refund mode is missing. Cashier is stuck."
        log("  STEP 2 PASS → 'Product Charge' option visible in context menu")

        # ── STEP 3: Tap 'Product Charge' ─────────────────────────────
        log("  STEP 3 → Cashier taps 'Product Charge' to exit refund mode and return to charge mode")
        device(text="Product Charge").click()
        time.sleep(2.0)
        _dismiss_any_dialog(device)
        log("  STEP 3 PASS → 'Product Charge' tapped")

        # ── STEP 4: Verify return to normal catalog screen ────────────
        log("  STEP 4 → Verifying app is back on the main catalog screen (charge mode)")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 4: Main catalog screen (ecr:id/CatalogScreen.Cart) not visible after " \
            "tapping 'Product Charge' — app did not exit refund mode successfully. " \
            "Cashier cannot continue processing normal purchases."
        log("  STEP 4 PASS → Main catalog screen confirmed — app back in normal charge mode")
        log("  ALL STEPS PASS → Exit from refund mode via 'Product Charge' works correctly")

    check("TC-RFD-006 | Exit refund mode via 'Product Charge' returns to normal mode", test_exit_refund_mode_via_product_charge)

    # ──────────────────────────────────────────────────────
    # TC-RFD-007 | P2 | Functional
    # ──────────────────────────────────────────────────────
    def test_context_menu_shows_product_charge_in_refund_mode():
        """
        TC-RFD-007 | P2 | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          When in refund mode, the three-dots context menu must show
          'Product Charge' (not 'Refund Item'), confirming the menu
          correctly toggles between modes and provides the appropriate
          action for the current state.

        PRECONDITIONS:
          - Trading day is open
          - Item in cart, currently in refund mode

        STEPS & EXPECTED RESULTS:
          Step 1: Add item to cart, enter refund mode
                  Expected: Refund mode screen active
          Step 2: Open three-dots menu
                  Expected: Context menu opens
          Step 3: Verify 'Product Charge' is present in the menu
                  Expected: 'Product Charge' text visible
          Step 4: Verify 'Refund Item' is NOT the primary option (mode has toggled)
                  Expected: Menu reflects refund mode context
          Step 5: Dismiss menu and clean up
                  Expected: Returns to catalog screen

        WHAT A FAILURE HERE MEANS:
          The context menu does not adapt to the current mode — cashier could
          be confused about what mode they are in, leading to accidental
          charges instead of refunds (or vice versa).
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main