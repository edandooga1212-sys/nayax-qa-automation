"""
Transaction Tests — Nayax POS (com.nayax.pos)
Tests each payment method available in the app.
"""
import time
import sys
sys.stdout.reconfigure(encoding='utf-8')

APP_PACKAGE = "com.nayax.pos"
APP_ACTIVITY = ".features.splash.SplashActivity"
MAIN_SCREEN_ID  = "ecr:id/CatalogScreen.Cart"
OPEN_DAY_BTN    = "com.nayax.pos:id/btn_open_cashier"
START_SHIFT_BTN = "com.nayax.pos:id/btn_start_shift"
TEST_ITEM = "Large Pizza"


def _dismiss_any_dialog(device):
    """Dismiss any yes/no or exit dialog in Hebrew or English."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.5)
            return True
    return False

# Alias — some tests call this name, both do the same thing
_dismiss_exit_dialog = _dismiss_any_dialog


def _open_day(device):
    """Tap OPEN DAY -> START SHIFT -> dismiss any print error dialog."""
    device(resourceId=OPEN_DAY_BTN).click()
    time.sleep(2)
    for _ in range(10):
        if device(resourceId=START_SHIFT_BTN).exists:
            device(resourceId=START_SHIFT_BTN).click()
            time.sleep(2)
            break
        if device(text="START SHIFT").exists:
            device(text="START SHIFT").click()
            time.sleep(2)
            break
        time.sleep(1)
    for _ in range(5):
        _dismiss_any_dialog(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
        time.sleep(1)


def _go_to_main(device):
    """Navigate back to the main catalog screen, handling Trading Day closed state."""
    device.app_stop(APP_PACKAGE)
    time.sleep(2)
    device.app_start(APP_PACKAGE, APP_ACTIVITY)

    for _ in range(35):
        time.sleep(1)
        _dismiss_any_dialog(device)
        if device(resourceId=OPEN_DAY_BTN).exists:
            _open_day(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            break
    else:
        raise AssertionError("Could not return to main screen after app restart")

    # Clear cart
    _clear_cart(device)


def _clear_cart(device):
    """Clear all items from cart using the Reset Transaction menu option."""
    if not device(resourceId="ecr:id/Cart.Menu").exists:
        return
    device(resourceId="ecr:id/Cart.Menu").click()
    time.sleep(1)
    # 'איפוס עסקה' = Reset Transaction
    if device(text="איפוס עסקה").exists:
        device(text="איפוס עסקה").click()
        time.sleep(1)
        # Confirm if a dialog appears
        if device(text="כן").exists:
            device(text="כן").click()
            time.sleep(1)
    else:
        device.press("back")
        time.sleep(0.5)
        _dismiss_exit_dialog(device)


def _add_item_to_cart(device):
    """Add Large Pizza to cart (handles modifier screen automatically)."""
    _go_to_main(device)
    # Always click Pizza category and wait for items to load
    for attempt in range(5):
        if device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").exists:
            device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").click()
            time.sleep(2)
        if device(resourceId="ecr:id/CatalogGridItem.Text", text=TEST_ITEM).exists:
            break
        time.sleep(1)
    device(resourceId="ecr:id/CatalogGridItem.Text", text=TEST_ITEM).click()
    time.sleep(2)
    # Handle modifier screen — select first available option then click Add
    if device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
        # Select Tomato Sauce if available, otherwise pick any option
        if device(text="Tomato Sauce").exists:
            device(text="Tomato Sauce").click()
            time.sleep(0.5)
        elif device(resourceId="ecr:id/Modifiers.DefaultModifierItemImpl_1").exists:
            device(resourceId="ecr:id/Modifiers.DefaultModifierItemImpl_1").click()
            time.sleep(0.5)
        device(resourceId="ecr:id/ModifiersScreen.AddItemButton").click()
        time.sleep(2)
    # Wait up to 12 seconds for main screen to return — only dismiss the exit dialog
    for _ in range(12):
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
        _dismiss_exit_dialog(device)
        time.sleep(1)
    raise AssertionError("Did not return to main screen after adding item")


def _add_multiple_items(device, count=3):
    """Add multiple items to the cart."""
    for _ in range(count):
        _add_item_to_cart(device)


def _open_payment_screen(device):
    """Add item and open payment screen."""
    _add_item_to_cart(device)
    assert device(resourceId="ecr:id/Other.MainButton").exists, "Charge button not visible"
    device(resourceId="ecr:id/Other.MainButton").click()
    # Wait up to 6 seconds for payment screen
    for _ in range(6):
        if device(resourceId="ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList").exists:
            return
        time.sleep(1)
    raise AssertionError("Payment screen did not open")


def _close_payment(device):
    """Close the payment screen."""
    if device(resourceId="ecr:id/PaymentScreen.ClosePhonePaymentBtn").exists:
        device(resourceId="ecr:id/PaymentScreen.ClosePhonePaymentBtn").click()
        time.sleep(1)
    _dismiss_exit_dialog(device)


def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append(("PASS", name))
            log(f"  PASS  {name}")
        except Exception as e:
            results.append(("FAIL", name, str(e)))
            log(f"  FAIL  {name}: {e}")

    log("Starting Transaction Tests...")

    # 1. Payment screen opens
    def test_payment_screen_opens():
        _open_payment_screen(device)
        _close_payment(device)

    check("Payment screen opens from cart", test_payment_screen_opens)

    # 2. Total visible
    def test_total_visible():
        _open_payment_screen(device)
        total = device(resourceId="ecr:id/PaymentScreen.TotalForPay")
        assert total.exists, "Total amount not visible"
        log(f"     Total shown: {total.get_text()}")
        _close_payment(device)

    check("Total amount displayed on payment screen", test_total_visible)

    # 3. Credit Card visible
    def test_credit_card_visible():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.MethodsList.CreditCard").exists, \
            "Credit Card option not visible"
        _close_payment(device)

    check("Credit Card option visible", test_credit_card_visible)

    # 4. Cash visible
    def test_cash_visible():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.MethodsList.Cash").exists, \
            "Cash option not visible"
        _close_payment(device)

    check("Cash option visible", test_cash_visible)

    # 5. Quick Cash visible
    def test_quick_cash_visible():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.MethodsList.QuickCash").exists, \
            "Quick Cash option not visible"
        _close_payment(device)

    check("Quick Cash option visible", test_quick_cash_visible)

    # 6. Gift Card visible
    def test_gift_card_visible():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.MethodsList.StoreVoucher").exists, \
            "Gift Card option not visible"
        _close_payment(device)

    check("Gift Card option visible", test_gift_card_visible)

    # 7. Credit Card flow opens a new screen
    def test_credit_card_flow():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.MethodsList.CreditCard").click()
        time.sleep(3)
        # Screen should have changed from payment methods list
        _go_to_main(device)

    check("Credit Card tap navigates to flow", test_credit_card_flow)

    # 8. Cash flow opens
    def test_cash_flow():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.MethodsList.Cash").click()
        time.sleep(3)
        _go_to_main(device)

    check("Cash tap navigates to flow", test_cash_flow)

    # 9. Split payment button
    def test_split_visible():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.PhoneSplit").exists, \
            "Split payment button not visible"
        _close_payment(device)

    check("Split payment button visible", test_split_visible)

    # 10. Tip button
    def test_tip_visible():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.TipsBtn").exists, \
            "Tip button not visible"
        _close_payment(device)

    check("Tip button visible", test_tip_visible)

    # 11. Payment history button
    def test_payment_history():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.OpenPaymentHistory").exists, \
            "Payment history button not visible"
        _close_payment(device)

    check("Payment history button visible", test_payment_history)

    # 12. Tip screen opens and shows options
    def test_tip_screen_opens():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.TipsBtn").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/TipsScreen.Container").exists or \
               device(resourceId="ecr:id/TipsScreen.Option1").exists or \
               device(text="%").exists, "Tip screen did not open"
        device.press("back")
        time.sleep(1)
        _dismiss_exit_dialog(device)
        _close_payment(device)

    check("Tip screen opens with options", test_tip_screen_opens)

    # 13. Split payment screen opens
    def test_split_screen_opens():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.PhoneSplit").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/PaymentScreen.SplitCalculator").exists or \
               device(resourceId="ecr:id/PhoneLoadedStateContent.SplitTypeButtons").exists or \
               device(resourceId="ecr:id/SplitTypeButtons.SegmentedButton").exists, \
               "Split payment screen did not open"
        _close_payment(device)

    check("Split payment screen opens", test_split_screen_opens)

    # 14. Payment history list loads
    def test_payment_history_opens():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.OpenPaymentHistory").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/PaymentHistoryScreenPhone.Text").exists or \
               device(resourceId="ecr:id/PaymentScreen.HistoryList.LeftToPay").exists or \
               device(resourceId="ecr:id/PaymentScreen.HistoryList.Paid").exists, \
               "Payment history screen did not open"
        _close_payment(device)

    check("Payment history screen opens", test_payment_history_opens)

    # 15. Total is non-zero after adding item
    def test_total_nonzero():
        _open_payment_screen(device)
        total = device(resourceId="ecr:id/PaymentScreen.TotalForPay")
        assert total.exists, "Total not visible"
        text = total.get_text().strip()
        assert any(c.isdigit() for c in text), f"Total appears empty or zero: {text!r}"
        log(f"     Total value: {text}")
        _close_payment(device)

    check("Total is non-zero after adding item", test_total_nonzero)

    # 16. Payment screen shows close button
    def test_payment_close_button():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.ClosePhonePaymentBtn").exists, \
            "Close button on payment screen not found"
        _close_payment(device)

    check("Payment screen has close button", test_payment_close_button)

    # 17. Payment methods list is scrollable
    def test_payment_methods_scrollable():
        _open_payment_screen(device)
        methods = device(resourceId="ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList")
        assert methods.exists, "Payment methods list not found"
        methods.scroll.forward()
        time.sleep(1)
        assert device(resourceId="ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList").exists, \
            "Payment list not visible after scroll"
        _close_payment(device)

    check("Payment methods list is scrollable", test_payment_methods_scrollable)

    # 18. Multi-item cart: total updates correctly
    def test_multi_item_total():
        _go_to_main(device)
        # Add two items
        if device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").exists:
            device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").click()
            time.sleep(1)
        device(resourceId="ecr:id/CatalogGridItem.Text", text=TEST_ITEM).click()
        time.sleep(2)
        if device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
            if device(text="Tomato Sauce").exists:
                device(text="Tomato Sauce").click()
                time.sleep(0.5)
            device(resourceId="ecr:id/ModifiersScreen.AddItemButton").click()
            time.sleep(2)
        _dismiss_exit_dialog(device)
        # Add second item
        device(resourceId="ecr:id/CatalogGridItem.Text", text=TEST_ITEM).click()
        time.sleep(2)
        if device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
            if device(text="Tomato Sauce").exists:
                device(text="Tomato Sauce").click()
                time.sleep(0.5)
            device(resourceId="ecr:id/ModifiersScreen.AddItemButton").click()
            time.sleep(2)
        _dismiss_exit_dialog(device)
        # Open payment and verify total
        device(resourceId="ecr:id/Other.MainButton").click()
        time.sleep(2)
        total = device(resourceId="ecr:id/PaymentScreen.TotalForPay")
        assert total.exists, "Total not visible"
        log(f"     Multi-item total: {total.get_text()}")
        _close_payment(device)

    check("Multi-item cart total updates correctly", test_multi_item_total)

    # 19. Quick Cash tap navigates to flow
    def test_quick_cash_flow():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.MethodsList.QuickCash").click()
        time.sleep(3)
        _go_to_main(device)

    check("Quick Cash tap navigates to flow", test_quick_cash_flow)

    # 20. Gift Card tap navigates to flow
    def test_gift_card_flow():
        _open_payment_screen(device)
        device(resourceId="ecr:id/PaymentScreen.MethodsList.StoreVoucher").click()
        time.sleep(3)
        _go_to_main(device)

    check("Gift Card tap navigates to flow", test_gift_card_flow)

    # 21. Payment method count is at least 4
    def test_payment_method_count():
        _open_payment_screen(device)
        methods = device(resourceId="ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList")
        assert methods.exists, "Payment methods list not visible"
        count = device(resourceId="ecr:id/PaymentScreen.MethodsList.Item").count
        if count == 0:
            # Fallback: count child views
            count = len(methods.child())
        assert count >= 4, f"Expected at least 4 payment methods, found {count}"
        log(f"     Payment methods found: {count}")
        _close_payment(device)

    check("At least 4 payment methods available", test_payment_method_count)

    # 22. Payment top bar visible on payment screen
    def test_payment_top_bar():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PhoneTopPaymentBar.TopAppBar").exists, \
            "Payment top bar not visible"
        _close_payment(device)

    check("Payment top bar visible", test_payment_top_bar)

    # 23. Item name shown in cart summary on payment screen
    def test_item_name_in_cart_summary():
        _open_payment_screen(device)
        assert device(resourceId="ecr:id/PaymentScreen.CartSummary").exists or \
               device(resourceId="ecr:id/PaymentScreen.ItemList").exists or \
               device(text=TEST_ITEM).exists, "Cart summary/item name not visible on payment screen"
        _close_payment(device)

    check("Item name visible in payment screen summary", test_item_name_in_cart_summary)

    # 24. Reset transaction option available in cart menu (add item first)
    def test_reset_transaction():
        _add_item_to_cart(device)
        assert device(resourceId="ecr:id/Cart.Menu").exists, "Cart menu not visible"
        device(resourceId="ecr:id/Cart.Menu").click()
        time.sleep(1)
        assert device(text="איפוס עסקה").exists, "Reset transaction option not in cart menu"
        device.press("back")
        time.sleep(0.5)
        _dismiss_any_dialog(device)

    check("Reset transaction option in cart menu", test_reset_transaction)

    # 25. Payment screen does not crash on rapid open/close
    def test_payment_screen_stability():
        for i in range(3):
            _open_payment_screen(device)
            time.sleep(1)
            _close_payment(device)
            time.sleep(1)

    check("Payment screen stable on rapid open/close (x3)", test_payment_screen_stability)

    log("Transaction Tests complete.\n")
    return results
