"""
Purchase Flow Tests — Nayax POS (com.nayax.pos)
================================================
Tests the complete purchase flow on the Nova 55F POS device:
  - Category selection from the category bar
  - Product selection from the catalog grid
  - Modifier screen interaction (select option + confirm)
  - Cart verification after adding item
  - Charge/Total button visibility and navigation
  - Payment screen verification (all payment methods present)
  - Cash payment method selection
  - Cash input screen verification with Approve button

Device: af8e6020 | App: com.nayax.pos v2.221.74.0 (build 4944)
"""
import time
import sys
sys.stdout.reconfigure(encoding='utf-8')

from tests.generated._shared import (
    go_to_main, dismiss, add_item, open_payment, close_payment,
    find_in_drawer, catalog_hamburger, tables_hamburger, three_dots, clear_cart,
    MAIN_SCREEN, HAMBURGER, TOTAL_BTN, PAYMENT_LIST, CART_MENU
)

APP_PACKAGE      = "com.nayax.pos"
APP_ACTIVITY     = ".features.splash.SplashActivity"
MAIN_SCREEN_ID   = "ecr:id/CatalogScreen.Cart"
OPEN_DAY_BTN     = "com.nayax.pos:id/btn_open_cashier"
START_SHIFT_BTN  = "com.nayax.pos:id/btn_start_shift"
CATEGORY_ITEM    = "ecr:id/CategoryItem.Text"
CATALOG_ITEM     = "ecr:id/CatalogGridItem.Text"
CHARGE_BTN       = "ecr:id/Other.MainButton"
PAYMENT_LIST_ID  = "ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList"
MODIFIER_ADD_BTN = "ecr:id/ModifiersScreen.AddItemButton"
MODIFIER_OPT_1   = "ecr:id/Modifiers.DefaultModifierItemImpl_1"
ITEMS_GRID       = "ecr:id/Phone.ItemsGrid"
CART_MENU_ID     = "ecr:id/Cart.Menu"


# ── Internal helpers ──────────────────────────────────────────────────────────

def _dismiss_any_dialog(device):
    """Dismiss any blocking dialog (Hebrew or English) so the test can continue."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss", "CLOSE"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.6)
            return True
    return False


def _open_day(device):
    """Tap Open Day → Start Shift → dismiss any print-error dialogs."""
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
    """Hard-restart the app and navigate to a clean catalog screen."""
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


def _safe_close_payment(device):
    """Best-effort: close payment screen if it is still open."""
    for txt in ["Close", "סגור", "Cancel", "ביטול", "Back", "BACK"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(1.0)
            return
    device.press("back")
    time.sleep(1.0)


def _clear_cart_if_needed(device):
    """If the cart menu button is visible, clear cart to reset state."""
    if device(resourceId=CART_MENU_ID).exists:
        clear_cart(device)
        time.sleep(1.2)


# ── Test suite ────────────────────────────────────────────────────────────────

def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, "PASS", ""))
            log(f"  ✓ PASS: {name}")
        except AssertionError as e:
            results.append((name, "FAIL", str(e)))
            log(f"  ✗ FAIL: {name} — {e}")
        except Exception as e:
            results.append((name, "ERROR", str(e)))
            log(f"  ✗ ERROR: {name} — {e}")

    # ══════════════════════════════════════════════════════════════════════════
    # TC-PUR-001 | P1 - CRITICAL | Smoke
    # Verify the main catalog screen loads and all key UI elements are present
    # ══════════════════════════════════════════════════════════════════════════
    def test_catalog_screen_ui_elements():
        """
        TC-PUR-001 | P1 - CRITICAL | Smoke
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the main catalog screen loads correctly with all essential
          UI components visible — category bar, item grid, and charge button.
          A cashier cannot start any sale if these elements are missing.

        PRECONDITIONS:
          - Trading day is open
          - At least one product category and one product exist

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and reach the main catalog screen
                  Expected: ecr:id/CatalogScreen.Cart is visible
          Step 2: Verify the catalog item grid is visible
                  Expected: ecr:id/Phone.ItemsGrid exists
          Step 3: Verify at least one category is visible in the category bar
                  Expected: ecr:id/CategoryItem.Text exists
          Step 4: Verify the Charge/Total button exists on screen
                  Expected: ecr:id/Other.MainButton is present

        WHAT A FAILURE HERE MEANS:
          The catalog screen is broken — no sales can be made at all.
        """
        log("  PRECONDITION → Launching app and reaching main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Confirm main catalog container is on screen ───────────────
        log("  STEP 1 → Cashier opens the app — verifying main catalog screen loaded")
        time.sleep(1.5)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Main catalog screen (ecr:id/CatalogScreen.Cart) not visible " \
            "— the app did not start correctly or trading day is closed"
        log("  STEP 1 PASS → Main catalog screen is visible")

        # ── STEP 2: Confirm item grid is rendered ─────────────────────────────
        log("  STEP 2 → Cashier looks at the product grid — verifying items grid is rendered")
        time.sleep(1.2)
        assert device(resourceId=ITEMS_GRID).exists(timeout=5), \
            "FAIL at Step 2: Catalog item grid (ecr:id/Phone.ItemsGrid) not visible " \
            "— cashier cannot see any products to sell"
        log("  STEP 2 PASS → Catalog item grid is visible")

        # ── STEP 3: Confirm category bar is present ───────────────────────────
        log("  STEP 3 → Cashier looks at the category bar — verifying at least one category exists")
        time.sleep(1.0)
        assert device(resourceId=CATEGORY_ITEM).exists(timeout=5), \
            "FAIL at Step 3: No category items (ecr:id/CategoryItem.Text) found " \
            "— category bar is missing, cashier cannot filter products"
        log("  STEP 3 PASS → At least one category is visible in the category bar")

        # ── STEP 4: Confirm charge button is visible ──────────────────────────
        log("  STEP 4 → Cashier checks the Charge/Total button is ready")
        time.sleep(1.0)
        assert device(resourceId=CHARGE_BTN).exists(timeout=5), \
            "FAIL at Step 4: Charge/Total button (ecr:id/Other.MainButton) not visible " \
            "— cashier cannot proceed to checkout"
        log("  STEP 4 PASS → Charge/Total button is present on screen")

        log("  ALL STEPS PASS → Main catalog screen fully verified with all key UI elements")

    check("TC-PUR-001: Catalog screen UI elements present on load", test_catalog_screen_ui_elements)

    # ══════════════════════════════════════════════════════════════════════════
    # TC-PUR-002 | P1 - CRITICAL | Functional
    # Verify category filter works and shows products for selected category
    # ══════════════════════════════════════════════════════════════════════════
    def test_category_filter_shows_items():
        """
        TC-PUR-002 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that tapping a category in the category bar filters the catalog
          grid to show products belonging to that category. This is the first step
          a cashier takes when finding an item to sell.

        PRECONDITIONS:
          - Trading day is open
          - 'Pizza' category exists with at least one product

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to main catalog screen
                  Expected: Catalog screen is visible
          Step 2: Tap the 'Pizza' category in the category bar
                  Expected: Category is tapped, grid updates
          Step 3: Verify the catalog grid is still visible after filtering
                  Expected: ecr:id/Phone.ItemsGrid is still rendered
          Step 4: Verify at least one product appears in the filtered grid
                  Expected: ecr:id/CatalogGridItem.Text exists with product name

        WHAT A FAILURE HERE MEANS:
          Category filtering is broken — cashiers cannot quickly find items,
          making the POS significantly slower to use.
        """
        log("  PRECONDITION → Starting fresh from main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Confirm we are on the catalog screen ──────────────────────
        log("  STEP 1 → Verifying we are on the main catalog screen before filtering")
        time.sleep(1.5)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Catalog screen not visible — cannot proceed with category filter test"
        log("  STEP 1 PASS → On main catalog screen")

        # ── STEP 2: Tap the Pizza category ───────────────────────────────────
        log("  STEP 2 → Cashier taps the 'Pizza' category to filter the product grid")
        pizza_cat = device(resourceId=CATEGORY_ITEM, text="Pizza")
        assert pizza_cat.exists(timeout=5), \
            "FAIL at Step 2: 'Pizza' category not found in category bar " \
            "— category may have been removed or renamed"
        pizza_cat.click()
        time.sleep(2.0)
        log("  STEP 2 PASS → 'Pizza' category tapped successfully")

        # ── STEP 3: Verify grid still rendered after filter ───────────────────
        log("  STEP 3 → Verifying catalog grid is still visible after tapping Pizza category")
        assert device(resourceId=ITEMS_GRID).exists(timeout=5), \
            "FAIL at Step 3: Item grid disappeared after tapping Pizza category " \
            "— filtering may have crashed the grid view"
        log("  STEP 3 PASS → Catalog grid still visible after category filter applied")

        # ── STEP 4: Confirm at least one product is shown ─────────────────────
        log("  STEP 4 → Verifying at least one pizza product appears in the filtered grid")
        assert device(resourceId=CATALOG_ITEM).exists(timeout=5), \
            "FAIL at Step 4: No products visible after selecting 'Pizza' category " \
            "— either the filter is broken or no Pizza products exist"
        visible_item = device(resourceId=CATALOG_ITEM).get_text()
        log(f"  STEP 4 PASS → Products visible after filter; first item seen: '{visible_item}'")

        log("  ALL STEPS PASS → Category filter correctly shows products for selected category")

    check("TC-PUR-002: Category filter displays items for selected category", test_category_filter_shows_items)

    # ══════════════════════════════════════════════════════════════════════════
    # TC-PUR-003 | P1 - CRITICAL | Functional
    # Verify tapping 'Large Pizza' opens the modifier screen
    # ══════════════════════════════════════════════════════════════════════════
    def test_product_tap_opens_modifier_screen():
        """
        TC-PUR-003 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that tapping a product that has required modifiers (Large Pizza)
          opens the modifier selection screen. This is critical because without this
          screen the cashier cannot complete customised orders.

        PRECONDITIONS:
          - Trading day is open
          - 'Large Pizza' exists in the catalog with a modifier group (Sauce: Choose one)

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to main catalog screen
                  Expected: Catalog screen visible
          Step 2: Tap 'Large Pizza' from the catalog grid
                  Expected: Modifier screen opens
          Step 3: Verify modifier screen title shows "Large Pizza"
                  Expected: Text "Large Pizza" visible on the modifier screen
          Step 4: Verify the Add button is present on the modifier screen
                  Expected: ecr:id/ModifiersScreen.AddItemButton is visible
          Step 5: Dismiss modifier screen — tap back / cancel to clean up
                  Expected: Return to catalog screen

        WHAT A FAILURE HERE MEANS:
          Products with required modifiers cannot be ordered — cashier is stuck.
        """
        log("  PRECONDITION → Starting fresh from main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)

        # ── STEP 1: Confirm catalog screen ────────────────────────────────────
        log("  STEP 1 → Confirming we are on the main catalog screen")
        time.sleep(1.5)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Catalog screen not visible — cannot start product tap test"
        log("  STEP 1 PASS → Catalog screen is visible")

        # ── STEP 2: Tap Large Pizza ───────────────────────────────────────────
        log("  STEP 2 → Cashier taps 'Large Pizza' from the catalog grid")
        large_pizza = device(resourceId=CATALOG_ITEM, text="Large Pizza")
        assert large_pizza.exists(timeout=5), \
            "FAIL at Step 2: 'Large Pizza' product not found in catalog grid " \
            "— product may have been removed"
        large_pizza.click()
        time.sleep(2.5)
        log("  STEP 2 PASS → 'Large Pizza' tapped, waiting for modifier screen")

        # ── STEP 3: Verify modifier screen title ──────────────────────────────
        log("  STEP 3 → Verifying modifier screen opened and shows 'Large Pizza' as the title")
        assert device(text="Large Pizza").exists(timeout=5), \
            "FAIL at Step 3: Modifier screen did not open or 'Large Pizza' title not visible " \
            "— tapping the product did not trigger the modifier flow"
        log("  STEP 3 PASS → Modifier screen is open with 'Large Pizza' title visible")

        # ── STEP 4: Verify Add button on modifier screen ──────────────────────
        log("  STEP 4 → Checking that the 'Add' button is present on the modifier screen")
        assert device(resourceId=MODIFIER_ADD_BTN).exists(timeout=5), \
            "FAIL at Step 4: 'Add' button (ecr:id/ModifiersScreen.AddItemButton) not found " \
            "on modifier screen — cashier cannot confirm modifier selection"
        log("  STEP 4 PASS → 'Add' button is visible on modifier screen")

        # ── STEP 5: Dismiss modifier screen cleanly ───────────────────────────
        log("  STEP 5 → Cashier presses Back to dismiss the modifier screen without adding item")
        device.press("back")
        time.sleep(1.8)
        _dismiss_any_dialog(device)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 5: Could not return to catalog screen after dismissing modifier screen " \
            "— navigation is broken"
        log("  STEP 5 PASS → Returned to catalog screen cleanly")

        log("  ALL STEPS PASS → Modifier screen opens correctly when tapping 'Large Pizza'")

    check("TC-PUR-003: Tapping product with modifier opens modifier screen", test_product_tap_opens_modifier_screen)

    # ══════════════════════════════════════════════════════════════════════════
    # TC-PUR-004 | P1 - CRITICAL | Functional
    # Full modifier selection flow: select option and confirm with Add button
    # ══════════════════════════════════════════════════════════════════════════
    def test_modifier_selection_and_add_to_cart():
        """
        TC-PUR-004 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms the full modifier interaction — tapping a modifier option
          (e.g. Tomato Sauce) and then tapping Add — correctly adds the item
          to the cart and returns to the catalog screen with the item visible.

        PRECONDITIONS:
          - Trading day is open
          - 'Large Pizza' exists with Sauce modifier group
          - Cart starts empty

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to main catalog screen and clear cart
                  Expected: Clean state, catalog visible
          Step 2: Tap 'Large Pizza' to open modifier screen
                  Expected: Modifier screen opens
          Step 3: Verify modifier options are visible (Sauce section)
                  Expected: At least one modifier option exists
          Step 4: Select the first modifier option (Tomato Sauce or first in list)
                  Expected: Option becomes selected/highlighted
          Step 5: Tap the Add button to confirm selection
                  Expected: Item added; returns to catalog screen
          Step 6: Verify item appears in the cart area
                  Expected: Cart reflects the added item; Charge button visible

        WHAT A FAILURE HERE MEANS:
          Modifier confirmation is broken — items with required modifiers cannot
          be added to the cart and cannot be sold.
        """
        log("  PRECONDITION → Starting fresh from main catalog screen, clearing cart")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        _clear_cart_if_needed(device)

        # ── STEP 1: Confirm clean catalog state ───────────────────────────────
        log("  STEP 1 → Confirming clean catalog screen before adding item")
        time.sleep(1.5)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Catalog screen not visible — cannot start modifier add test"
        log("  STEP 1 PASS → Clean catalog screen ready")

        # ── STEP 2: Tap Large Pizza ───────────────────────────────────────────
        log("  STEP 2 → Cashier taps 'Large Pizza' from the catalog grid")
        large_pizza = device(resourceId=CATALOG_ITEM, text="Large Pizza")
        assert large_pizza.exists(timeout=5), \
            "FAIL at Step 2: 'Large Pizza' not found in catalog grid"
        large_pizza.click()
        time.sleep(2.5)
        log("  STEP 2 PASS → Modifier screen should be opening")

        # ── STEP 3: Verify modifier screen and options visible ─────────────────
        log("  STEP 3 → Verifying modifier screen is open and sauce options are visible")
        assert device(resourceId=MODIFIER_ADD_BTN).exists(timeout=5), \
            "FAIL at Step 3: Modifier screen did not open (Add button not found) " \
            "— product tap did not trigger modifier flow"
        # Check sauce options visible (Pesto, Alfredo, or Tomato Sauce)
        sauce_visible = (
            device(text="Tomato Sauce").exists or
            device(text="Pesto").exists or
            device(text="Alfredo").exists or
            device(resourceId=MODIFIER_OPT_1).exists
        )
        assert sauce_visible, \
            "FAIL at Step 3: No modifier options visible on the modifier screen " \
            "— Sauce options (Pesto/Alfredo/Tomato Sauce) not found"
        log("  STEP 3 PASS → Modifier screen open with sauce options visible")

        # ── STEP 4: Select a modifier option ─────────────────────────────────
        log("  STEP 4 → Cashier selects 'Tomato Sauce' modifier option")
        if device(text="Tomato Sauce").exists:
            device(text="Tomato Sauce").click()
            log("  STEP 4 → Tapped 'Tomato Sauce'")
        elif device(text="Pesto").exists:
            device(text="Pesto").click()
            log("  STEP 4 → Tapped 'Pesto' (Tomato Sauce not found, used fallback)")
        elif device(text="Alfredo").exists:
            device(text="Alfredo").click()
            log("  STEP 4 → Tapped 'Alfredo' (using second fallback)")
        elif device(resourceId=MODIFIER_OPT_1).exists:
            device(resourceId=MODIFIER_OPT_1).click()
            log("  STEP 4 → Tapped first modifier option by resource ID")
        else:
            raise AssertionError(
                "FAIL at Step 4: Could not find any modifier option to select "
                "— Tomato Sauce, Pesto, Alfredo, and DefaultModifierItemImpl_1 all missing"
            )
        time.sleep(1.2)
        log("  STEP 4 PASS → Modifier option selected")

        # ── STEP 5: Tap Add button ────────────────────────────────────────────
        log("  STEP 5 → Cashier taps the 'Add' button to confirm modifier and add to cart")
        assert device(resourceId=MODIFIER_ADD_BTN).exists(timeout=3), \
            "FAIL at Step 5: Add button disappeared before it could be tapped " \
            "— modifier screen may have auto-dismissed or crashed"
        device(resourceId=MODIFIER_ADD_BTN).click()
        time.sleep(2.5)
        _dismiss_any_dialog(device)
        log("  STEP 5 PASS → Add button tapped")

        # ── STEP 6: Verify item is in cart and charge button visible ──────────
        log("  STEP 6 → Verifying the item was added to cart and Charge button is active")
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 6: Did not return to catalog screen after tapping Add " \
            "— modifier screen may still be open or navigation is broken"
        assert device(resourceId=CHARGE_BTN).exists(timeout=5), \
            "FAIL at Step 6: Charge/Total button (ecr:id/Other.MainButton) not visible " \
            "after adding item to cart — item may not have been added"
        log("  STEP 6 PASS → Item added to cart; Charge button visible and ready")

        log("  ALL STEPS PASS → Full modifier selection and Add to Cart flow verified")

        # Cleanup
        _clear_cart_if_needed(device)

    check("TC-PUR-004: Modifier selection and Add to Cart completes successfully", test_modifier_selection_and_add_to_cart)

    # ══════════════════════════════════════════════════════════════════════════
    # TC-PUR-005 | P1 - CRITICAL | Functional
    # Verify tapping the Charge button opens the payment screen
    # ══════════════════════════════════════════════════════════════════════════
    def test_charge_button_opens_payment_screen():
        """
        TC-PUR-005 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that after adding an item to the cart, tapping the yellow
          Charge/Total button successfully opens the payment screen. This is
          the critical transition that allows a sale to be completed.

        PRECONDITIONS:
          - Trading day is open
          - At least one item has been added to the cart

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to main catalog screen
                  Expected: Catalog screen is visible
          Step 2: Add an item to the cart (using add_item helper)
                  Expected: Cart has at least one item; Charge button visible
          Step 3: Tap the Charge/Total button
                  Expected: Payment screen opens
          Step 4: Verify the payment method list is visible
                  Expected: ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList exists

        WHAT A FAILURE HERE MEANS:
          Customers cannot pay — no transaction can be completed. This is a
          P1 revenue-blocking defect.
        """
        log("  PRECONDITION → Starting fresh from main catalog screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        _clear_cart_if_needed(device)

        # ── STEP 1: Confirm catalog screen ────────────────────────────────────
        log("  STEP 1 → Confirming catalog screen is ready")
        time.sleep(1.5)
        assert device(resourceId=MAIN_SCREEN_ID).exists(timeout=5), \
            "FAIL at Step 1: Catalog screen not visible — cannot proceed"
        log("  STEP 1 PASS → Catalog screen confirmed")

        # ── STEP 2: Add item to cart ──────────────────────────────────────────
        log("  STEP 2 → Cashier adds an item to the cart using the standard add flow")
        add_item(device)
        time.sleep(2.0)
        _dismiss_any_dialog(device)
        assert device(resourceId=CHARGE_BTN).exists(timeout=5), \
            "FAIL at Step 2: Charge button not visible after adding item to cart " \
            "— item was not added or UI is not refreshing"
        log("  STEP 2 PASS → Item added to cart; Charge button is visible")

        # ── STEP 3: Tap the Charge/Total button ───────────────────────────────
        log("  STEP 3 → Cashier taps the yellow Charge/Total button to proceed to payment")
        device(resourceId=CHARGE_BTN).click()
        time.sleep(2.8)
        _dismiss_any_dialog(device)
        log("  STEP 3 PASS → Charge button tapped, waiting for payment screen")

        # ── STEP 4: Verify payment screen opened ──────────────────────────────
        log("  STEP 4 → Verifying payment screen opened with payment method list visible")
        assert device(resourceId=PAYMENT_LIST_ID).exists(timeout=6), \
            "FAIL at Step 4: Payment method list (ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList) " \
            "not visible after tapping Charge button — payment screen did not open"
        log("  STEP 4 PASS → Payment screen opened; payment method list is visible")

        log("  ALL STEPS PASS → Charge button successfully navigates to payment screen")

        # Cleanup
        _safe_close_payment(device)
        time.sleep(1.5)
        _dismiss_any_dialog(device)
        _clear_cart_if_needed(device)

    check("TC-PUR-005: Charge button opens payment screen", test_charge_button_opens_payment_screen)

    # ══════════════════════════════════════════════════════════════════════════
    # TC-PUR-006 | P1 - CRITICAL | Functional
    # Verify all required payment methods are present on the payment screen
    # ══════════════════════════════════════════════════════════════════════════
    def test_all_payment_methods_visible():
        """
        TC-PUR-006 | P1 - CRITICAL | Functional
        ─────────────────────────────────────────────────
        WHAT THIS TEST VERIFIES:
          Confirms that the payment screen shows all expected payment options:
          Cash, Credit Card, Quick Cash, and Gift Card. Missing payment methods
          would prevent customers from paying in certain ways.

        PRECONDITIONS:
          - Trading day is open
          - At least one item in cart
          - Payment screen is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to catalog and add an item
                  Expected: Cart has item; Charge button visible
          Step 2: Tap Charge button to open payment screen
                  Expected: Payment screen with method list visible
          Step 3: Verify 'Cash' payment option is listed
                  Expected: Text "Cash" visible in payment list
          Step 4: Verify 'Credit Card' payment option is listed
                  Expected: Text "Credit Card" or equivalent visible
          Step 5: Verify 'Quick Cash' payment option is listed
                  Expected: Text "Quick Cash" visible
          Step 6: Verify 'Gift Card' payment option is listed
                  Expected: Text "Gift Card" visible

        WHAT A FAILURE HERE MEANS:
          One or more payment methods are unavailable — customers with only
          that payment type cannot complete their purchase.
        """
        log("  PRECONDITION → Starting fresh, adding item, opening payment screen")
        _go_to_main(device)
        _dismiss_any_dialog(device)
        _clear_cart_if_needed(device)

        # ── STEP 1: Add item to cart ──────────────────────────────────────────
        log("  STEP 1 → Cashier adds an item to the cart")
        add_item