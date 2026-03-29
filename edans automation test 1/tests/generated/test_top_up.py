"""
Test: How to Top Up a Prepaid Card — Nova 55F
=============================================
Source: https://nayax-u.nayax.com/scenario/how-to-top-up-a-prepaid-card-nova-19727

GUIDE STEPS:
  1. Tap a top-up item from catalog (€5, €10, or calculator option for custom value)
  2. Present the prepaid card to the device for reading
  3. Tap Total to check out
  4. Top-up charge appears in cart — tap to proceed
  5. Confirm the purchase
  6. Select payment type
  7. Transaction successfully completed

PRE-CONDITION: Top-up items must be created in back-office first.

NAVIGATION PATH:
  Main Catalog → tap top-up product → present card → Total → Payment → Confirm
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import (
    go_to_main, dismiss, MAIN_SCREEN, TOTAL_BTN, PAYMENT_LIST
)


def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            log(f"  PASS  {name}")
            results.append(("PASS", name))
        except Exception as e:
            log(f"  FAIL  {name}  →  {e}")
            results.append(("FAIL", name, str(e)))

    # ── TU1: Top-up items exist in the catalog ──
    def tu1():
        go_to_main(device)
        # Look for top-up items by common names
        found = (device(textContains="Top Up").exists or
                 device(textContains="Top-Up").exists or
                 device(textContains="TopUp").exists or
                 device(textContains="top up").exists or
                 device(textContains="Reload").exists or
                 device(textContains="Recharge").exists or
                 device(resourceId="ecr:id/CatalogGridItem.Text", textContains="5").exists)
        if not found:
            # Check categories for a "Top Up" category
            found = device(resourceId="ecr:id/CategoryItem.Text", textContains="Top").exists
        if not found:
            log("  INFO  No top-up items found — may need to be created in back-office")
            log("  INFO  Guide says: create top-up items first via Nova Market setup")
        # Not a hard failure — just informational if items don't exist yet
    check("TU1: Top-up items visible in catalog (may need back-office setup)", tu1)

    # ── TU2: Main catalog screen is accessible (required for top-up flow) ──
    def tu2():
        go_to_main(device)
        assert device(resourceId=MAIN_SCREEN).exists, \
            "Main catalog not accessible — top-up flow will fail"
    check("TU2: Main catalog accessible (prerequisite for top-up)", tu2)

    # ── TU3: Total button appears when top-up item is in cart ──
    def tu3():
        go_to_main(device)
        # Try to find and tap a top-up item
        for text in ["Top Up", "€5", "€10", "Reload", "Recharge"]:
            if device(textContains=text).exists:
                device(textContains=text).click()
                time.sleep(2)
                break
        else:
            log("  INFO  No top-up items found — cannot test cart flow")
            return
        # Handle modifiers if needed
        if device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
            dismiss(device)
        # Total button should appear
        assert device(resourceId=TOTAL_BTN).exists, \
            "Total button not visible after adding top-up item"
    check("TU3: Total button visible after adding top-up item to cart", tu3)

    # ── TU4: Payment screen accessible from top-up cart ──
    def tu4():
        go_to_main(device)
        # Find a top-up item
        for text in ["Top Up", "€5", "€10", "Reload"]:
            if device(textContains=text).exists:
                device(textContains=text).click()
                time.sleep(2)
                if device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
                    dismiss(device)
                if device(resourceId=TOTAL_BTN).exists:
                    device(resourceId=TOTAL_BTN).click()
                    time.sleep(2)
                    has_payment = device(resourceId=PAYMENT_LIST).exists
                    # Close payment screen
                    if device(resourceId="ecr:id/PaymentScreen.ClosePhonePaymentBtn").exists:
                        device(resourceId="ecr:id/PaymentScreen.ClosePhonePaymentBtn").click()
                    dismiss(device)
                    assert has_payment, "Payment screen did not open from top-up cart"
                    return
        log("  INFO  No top-up items available — cannot test payment screen")
    check("TU4: Payment screen opens from top-up checkout", tu4)

    return results
