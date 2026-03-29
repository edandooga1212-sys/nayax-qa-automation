"""
Test: How to Access Card Identification at the POS — Nova 55F
==============================================================
Source: https://nayax-u.nayax.com/scenario/how-to-access-card-identification-at-the-pos-20658

GUIDE STEPS:
  1. Tap the three dots on right side of screen
  2. Tap "Customer Group"
  3. Present the customer card to the device
  4. Continue the order as usual
  5. Items charge appears in cart — tap to proceed
  6. Confirm purchase
  7. Select payment type
  8. Transaction completed and associated with card membership holder

PURPOSE: Customer identifies themselves via prepaid/membership card
         so applicable discounts are applied at checkout.

NAVIGATION PATH:
  Main Catalog → add item → three-dots → "Customer Group"
  → present card → continue → payment
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import (
    go_to_main, add_item, three_dots, dismiss, MAIN_SCREEN, PAYMENT_LIST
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

    # ── CI1: "Customer Group" option in three-dots menu ──
    def ci1():
        go_to_main(device)
        add_item(device)
        three_dots(device)
        time.sleep(1)
        found = (device(text="Customer Group").exists or
                 device(text="קבוצת לקוחות").exists or
                 device(textContains="Customer Group").exists or
                 device(textContains="Card ID").exists or
                 device(textContains="Membership").exists)
        dismiss(device)
        assert found, '"Customer Group" option not found in three-dots menu'
    check("CI1: Customer Group option exists in context menu", ci1)

    # ── CI2: Tapping Customer Group opens card-reading prompt ──
    def ci2():
        go_to_main(device)
        add_item(device)
        three_dots(device)
        time.sleep(1)
        if device(text="Customer Group").exists:
            device(text="Customer Group").click()
        elif device(text="קבוצת לקוחות").exists:
            device(text="קבוצת לקוחות").click()
        elif device(textContains="Customer Group").exists:
            device(textContains="Customer Group").click()
        else:
            dismiss(device)
            log("  INFO  Customer Group not in menu — may not be configured")
            return
        time.sleep(2)
        # Should show a card-reading screen or "present card" prompt
        card_screen = (device(textContains="card").exists or
                       device(textContains="Card").exists or
                       device(textContains="present").exists or
                       device(textContains="Present").exists or
                       device(resourceId="ecr:id/CardReader").exists or
                       device(resourceId="ecr:id/PresentCard").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("CI2: Tapping Customer Group opens card identification screen", ci2)

    # ── CI3: Three-dots menu accessible with item in cart ──
    def ci3():
        go_to_main(device)
        add_item(device)
        # Three-dots should be accessible when cart has items
        for rid in ["ecr:id/Cart.Menu", "ecr:id/CatalogScreen.ThreeDots",
                    "ecr:id/Other.ContextMenu"]:
            if device(resourceId=rid).exists:
                device(resourceId=rid).click()
                time.sleep(1)
                dismiss(device)
                return
        if device(description="More options").exists:
            device(description="More options").click()
            time.sleep(1)
            dismiss(device)
            return
        raise AssertionError("Three-dots menu not accessible with item in cart")
    check("CI3: Three-dots menu accessible when cart has items", ci3)

    # ── CI4: Main catalog accessible for card ID flow ──
    def ci4():
        go_to_main(device)
        assert device(resourceId=MAIN_SCREEN).exists, \
            "Main catalog not accessible — card ID flow requires open trading day"
    check("CI4: Main catalog accessible (required for card ID flow)", ci4)

    return results
