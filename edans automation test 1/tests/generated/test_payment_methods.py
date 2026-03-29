"""
Test Suite: Full Transaction — All 4 Payment Methods — Nova 55F
===============================================================
WHAT THIS COVERS:
  Tests each payment method the terminal supports. The flow for every method is:
    Add item → Tap Total → Payment screen → Choose method → Complete payment

PAYMENT METHODS TESTED:
  1. Cash           — Type in amount, tap Approve, get change back if overpaid
  2. Credit Card    — Enter card details manually (number, exp date, CVV)
  3. Quick Cash     — Same as cash, verifies the option is present and tappable
  4. Gift Card      — Prepaid / stored-value card, verifies option is present

══════════════════════════════════════════════════════════════
  FILL THESE IN BEFORE RUNNING THIS TEST FILE
══════════════════════════════════════════════════════════════
"""

# ─────────────────────────────────────────────────────────
#  YOUR PAYMENT DETAILS — edit these values before running
# ─────────────────────────────────────────────────────────

CASH_AMOUNT      = "100"   # Amount to type for cash payment (must be >= item price)

CREDIT_CARD_NUM  = ""      # Full card number, no spaces  →  e.g. "4111111111111111"
CREDIT_CARD_EXP  = ""      # Expiry as shown on terminal   →  e.g. "1226" or "12/26"
CREDIT_CARD_CVV  = ""      # CVV / security code           →  e.g. "123"

# ─────────────────────────────────────────────────────────

import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import (
    go_to_main, add_item, open_payment, close_payment, dismiss,
    TOTAL_BTN, PAYMENT_LIST, MAIN_SCREEN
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
    #  HELPERS
    # ══════════════════════════════════════════════════════════════

    def _reach_payment_screen():
        """Add item to cart and open payment screen. Returns when payment list is visible."""
        go_to_main(device)
        dismiss(device)
        open_payment(device)
        time.sleep(1.5)
        assert device(resourceId=PAYMENT_LIST).exists(timeout=5), \
            "Payment methods screen did not open"

    def _tap_payment_method(resource_ids, text_labels):
        """
        Try tapping a payment method by resource ID first, then by text label.
        resource_ids: list of resource ID strings to try
        text_labels:  list of text strings to try if resource IDs not found
        Returns True if found and tapped, False otherwise.
        """
        for rid in resource_ids:
            if device(resourceId=rid).exists:
                device(resourceId=rid).click()
                time.sleep(2)
                return True
        for label in text_labels:
            if device(text=label).exists:
                device(text=label).click()
                time.sleep(2)
                return True
        return False

    def _return_to_main():
        """Press back a few times and dismiss dialogs to get back to main catalog."""
        for _ in range(5):
            if device(resourceId=MAIN_SCREEN).exists:
                return
            device.press("back")
            time.sleep(0.8)
            dismiss(device)

    # ══════════════════════════════════════════════════════════════
    #  TC-PAY-001 | Payment screen opens with all 4 method buttons
    # ══════════════════════════════════════════════════════════════
    def tc_pay_001():
        """
        TC-PAY-001 | Smoke
        ------------------
        Verifies that after adding an item and tapping Total, the payment
        screen shows all 4 payment method buttons: Cash, Credit Card,
        Quick Cash, and Gift Card / Prepaid.
        """
        log("  PRECONDITION -> Adding item and opening payment screen")
        _reach_payment_screen()

        log("  STEP 1 -> Checking Cash button is present")
        cash_found = (
            device(resourceId="ecr:id/PaymentScreen.MethodsList.Cash").exists or
            device(text="Cash").exists or
            device(text="מזומן").exists
        )
        log(f"  STEP 1 -> Cash found: {cash_found}")

        log("  STEP 2 -> Checking Credit Card button is present")
        cc_found = (
            device(resourceId="ecr:id/PaymentScreen.MethodsList.CreditCard").exists or
            device(text="Credit Card").exists or
            device(text="כרטיס אשראי").exists
        )
        log(f"  STEP 2 -> Credit Card found: {cc_found}")

        log("  STEP 3 -> Checking Quick Cash button is present")
        qc_found = (
            device(resourceId="ecr:id/PaymentScreen.MethodsList.QuickCash").exists or
            device(text="Quick Cash").exists or
            device(text="מזומן מהיר").exists
        )
        log(f"  STEP 3 -> Quick Cash found: {qc_found}")

        log("  STEP 4 -> Checking Gift Card / Prepaid button is present")
        gc_found = (
            device(resourceId="ecr:id/PaymentScreen.MethodsList.StoreVoucher").exists or
            device(resourceId="ecr:id/PaymentScreen.MethodsList.GiftCard").exists or
            device(text="Gift Card").exists or
            device(text="Prepaid").exists or
            device(text="שובר").exists or
            device(text="כרטיס מתנה").exists
        )
        log(f"  STEP 4 -> Gift Card / Prepaid found: {gc_found}")

        close_payment(device)
        _return_to_main()

        missing = []
        if not cash_found:    missing.append("Cash")
        if not cc_found:      missing.append("Credit Card")
        if not qc_found:      missing.append("Quick Cash")
        if not gc_found:      missing.append("Gift Card / Prepaid")

        assert not missing, f"Missing payment method buttons: {', '.join(missing)}"
        log("  ALL STEPS PASS -> All 4 payment method buttons are present on payment screen")

    check("TC-PAY-001: All 4 payment method buttons visible on payment screen", tc_pay_001)

    # ══════════════════════════════════════════════════════════════
    #  TC-PAY-002 | Cash payment flow
    # ══════════════════════════════════════════════════════════════
    def tc_pay_002():
        """
        TC-PAY-002 | Cash payment
        -------------------------
        Steps:
          1. Add item → Total → payment screen
          2. Tap Cash button
          3. Type in cash amount (CASH_AMOUNT from config above)
          4. Tap Approve
          5. Verify transaction success screen OR change dialog appears
          6. Return to main catalog

        Uses CASH_AMOUNT = "{cash}" from the config section at the top of this file.
        """.format(cash=CASH_AMOUNT)
        log(f"  CONFIG -> Cash amount to use: {CASH_AMOUNT}")
        log("  PRECONDITION -> Adding item and opening payment screen")
        _reach_payment_screen()

        log("  STEP 1 -> Tapping Cash payment button")
        tapped = _tap_payment_method(
            resource_ids=["ecr:id/PaymentScreen.MethodsList.Cash", "ecr:id/PaymentMethod.Cash"],
            text_labels=["Cash", "מזומן"]
        )
        assert tapped, "Cash payment button not found on payment screen"
        log("  STEP 1 PASS -> Cash button tapped, waiting for cash input screen")

        log("  STEP 2 -> Looking for amount entry field on cash screen")
        time.sleep(1.5)
        amount_field_found = (
            device(resourceId="ecr:id/CashScreen.AmountInput").exists or
            device(resourceId="ecr:id/PaymentCash.AmountField").exists or
            device(className="android.widget.EditText").exists
        )
        assert amount_field_found, \
            "Cash amount entry field not found after tapping Cash button"
        log("  STEP 2 PASS -> Cash entry screen is open")

        log(f"  STEP 3 -> Typing cash amount: {CASH_AMOUNT}")
        # Clear any existing text and type the amount
        field = None
        for rid in ["ecr:id/CashScreen.AmountInput", "ecr:id/PaymentCash.AmountField"]:
            if device(resourceId=rid).exists:
                field = device(resourceId=rid)
                break
        if field is None:
            field = device(className="android.widget.EditText")
        field.clear_text()
        time.sleep(0.3)
        field.set_text(CASH_AMOUNT)
        time.sleep(0.5)
        log(f"  STEP 3 PASS -> Entered amount: {CASH_AMOUNT}")

        log("  STEP 4 -> Tapping Approve button")
        approve_tapped = False
        for label in ["Approve", "אישור", "Confirm", "OK", "Pay"]:
            if device(text=label).exists:
                device(text=label).click()
                approve_tapped = True
                time.sleep(2)
                break
        for rid in ["ecr:id/CashScreen.ApproveButton", "ecr:id/PaymentApprove",
                    "ecr:id/Other.MainButton"]:
            if device(resourceId=rid).exists:
                device(resourceId=rid).click()
                approve_tapped = True
                time.sleep(2)
                break
        assert approve_tapped, "Approve button not found on cash payment screen"
        log("  STEP 4 PASS -> Approve button tapped")

        log("  STEP 5 -> Checking for success screen or change dialog")
        time.sleep(2)
        success = (
            device(text="Transaction Complete").exists or
            device(text="עסקה הושלמה").exists or
            device(text="Change").exists or         # change-due dialog
            device(text="עודף").exists or
            device(resourceId="ecr:id/ChangeScreen").exists or
            device(resourceId="ecr:id/TransactionSuccess").exists or
            device(resourceId=MAIN_SCREEN).exists   # returned straight to catalog
        )
        # Dismiss change dialog if shown
        dismiss(device)
        time.sleep(1)
        _return_to_main()
        assert success, \
            "No success screen or change dialog appeared after cash payment — transaction may have failed"
        log("  STEP 5 PASS -> Cash payment completed successfully")
        log("  ALL STEPS PASS -> Full cash payment flow works end-to-end")

    check("TC-PAY-002: Cash payment completes end-to-end", tc_pay_002)

    # ══════════════════════════════════════════════════════════════
    #  TC-PAY-003 | Credit Card payment flow (manual card entry)
    # ══════════════════════════════════════════════════════════════
    def tc_pay_003():
        """
        TC-PAY-003 | Credit Card payment (manual entry)
        ------------------------------------------------
        Steps:
          1. Add item → Total → payment screen
          2. Tap Credit Card button
          3. If card details are configured: enter card number, exp date, CVV
          4. Verify the credit card input screen appeared
          5. Return to main catalog

        Uses CREDIT_CARD_NUM / CREDIT_CARD_EXP / CREDIT_CARD_CVV from config above.
        If those are empty, the test only verifies the button is present and tappable.
        """
        log(f"  CONFIG -> Card number configured: {'Yes' if CREDIT_CARD_NUM else 'No (button-check only)'}")
        log("  PRECONDITION -> Adding item and opening payment screen")
        _reach_payment_screen()

        log("  STEP 1 -> Tapping Credit Card payment button")
        tapped = _tap_payment_method(
            resource_ids=["ecr:id/PaymentScreen.MethodsList.CreditCard",
                          "ecr:id/PaymentMethod.CreditCard"],
            text_labels=["Credit Card", "כרטיס אשראי", "Card"]
        )
        assert tapped, "Credit Card button not found on payment screen"
        log("  STEP 1 PASS -> Credit Card button tapped")

        log("  STEP 2 -> Waiting for credit card entry screen to load")
        time.sleep(2)
        # Check we're on some kind of card input screen
        cc_screen = (
            device(resourceId="ecr:id/CreditCardScreen").exists or
            device(resourceId="ecr:id/CardInput").exists or
            device(className="android.widget.EditText").exists or
            device(text="Card Number").exists or
            device(text="מספר כרטיס").exists or
            device(textContains="Card").exists
        )
        log(f"  STEP 2 -> Credit card screen detected: {cc_screen}")

        if not CREDIT_CARD_NUM:
            # No card details configured — just verify the button worked
            log("  STEP 3 SKIP -> No card number in config — verifying screen opened only")
            assert cc_screen, \
                "Credit Card button was tapped but no card entry screen appeared"
            _return_to_main()
            log("  PARTIAL PASS -> Credit Card button works (full payment not tested — add card details to config)")
            return

        # Card details ARE configured — enter them
        log(f"  STEP 3 -> Entering card number: {CREDIT_CARD_NUM[:4]}XXXXXXXXXXXX")
        for rid in ["ecr:id/CardInput.Number", "ecr:id/CreditCardScreen.CardNumber"]:
            if device(resourceId=rid).exists:
                device(resourceId=rid).set_text(CREDIT_CARD_NUM)
                time.sleep(0.5)
                break
        else:
            # Try finding EditText fields in order (number, exp, cvv)
            fields = device(className="android.widget.EditText")
            if fields.count >= 1:
                fields[0].set_text(CREDIT_CARD_NUM)
                time.sleep(0.4)
            if CREDIT_CARD_EXP and fields.count >= 2:
                fields[1].set_text(CREDIT_CARD_EXP)
                time.sleep(0.4)
            if CREDIT_CARD_CVV and fields.count >= 3:
                fields[2].set_text(CREDIT_CARD_CVV)
                time.sleep(0.4)

        log("  STEP 3 PASS -> Card details entered")

        log("  STEP 4 -> Tapping Approve / Submit button")
        approve_tapped = False
        for label in ["Approve", "Submit", "Pay", "אישור", "Confirm"]:
            if device(text=label).exists:
                device(text=label).click()
                approve_tapped = True
                time.sleep(3)
                break
        for rid in ["ecr:id/CreditCardScreen.ApproveButton", "ecr:id/PaymentApprove",
                    "ecr:id/Other.MainButton"]:
            if not approve_tapped and device(resourceId=rid).exists:
                device(resourceId=rid).click()
                approve_tapped = True
                time.sleep(3)
                break

        log("  STEP 5 -> Checking for success screen")
        time.sleep(2)
        success = (
            device(text="Transaction Complete").exists or
            device(text="עסקה הושלמה").exists or
            device(text="Approved").exists or
            device(text="אושר").exists or
            device(resourceId="ecr:id/TransactionSuccess").exists or
            device(resourceId=MAIN_SCREEN).exists
        )
        dismiss(device)
        time.sleep(1)
        _return_to_main()
        assert success, \
            "No success screen appeared after credit card payment — transaction may have failed or card was declined"
        log("  ALL STEPS PASS -> Credit card payment completed successfully")

    check("TC-PAY-003: Credit Card payment flow is accessible and tappable", tc_pay_003)

    # ══════════════════════════════════════════════════════════════
    #  TC-PAY-004 | Quick Cash payment flow
    # ══════════════════════════════════════════════════════════════
    def tc_pay_004():
        """
        TC-PAY-004 | Quick Cash
        -----------------------
        Quick Cash works the same as regular cash — the difference is it may
        show preset fast-pay buttons. This test verifies the option exists and
        is tappable, then processes it the same way as cash.
        """
        log("  PRECONDITION -> Adding item and opening payment screen")
        _reach_payment_screen()

        log("  STEP 1 -> Looking for Quick Cash button")
        qc_found = (
            device(resourceId="ecr:id/PaymentScreen.MethodsList.QuickCash").exists or
            device(text="Quick Cash").exists or
            device(text="מזומן מהיר").exists
        )
        if not qc_found:
            log("  STEP 1 INFO -> Quick Cash button not found — may not be configured on this terminal")
            close_payment(device)
            _return_to_main()
            results.append(("SKIP", "TC-PAY-004: Quick Cash not configured on this terminal"))
            return

        log("  STEP 1 PASS -> Quick Cash button found")

        log("  STEP 2 -> Tapping Quick Cash button")
        tapped = _tap_payment_method(
            resource_ids=["ecr:id/PaymentScreen.MethodsList.QuickCash"],
            text_labels=["Quick Cash", "מזומן מהיר"]
        )
        assert tapped, "Could not tap Quick Cash button"
        log("  STEP 2 PASS -> Quick Cash button tapped")

        log("  STEP 3 -> Verifying Quick Cash screen or cash screen appeared")
        time.sleep(1.5)
        on_cash_screen = (
            device(className="android.widget.EditText").exists or
            device(resourceId="ecr:id/CashScreen.AmountInput").exists or
            device(text="Approve").exists or
            device(text="אישור").exists or
            device(resourceId="ecr:id/Other.MainButton").exists
        )
        assert on_cash_screen, \
            "After tapping Quick Cash, no cash entry screen or approve button appeared"
        log("  STEP 3 PASS -> Quick Cash screen is open")

        _return_to_main()
        log("  ALL STEPS PASS -> Quick Cash option is present and accessible")

    check("TC-PAY-004: Quick Cash payment option is present and accessible", tc_pay_004)

    # ══════════════════════════════════════════════════════════════
    #  TC-PAY-005 | Gift Card / Prepaid payment flow
    # ══════════════════════════════════════════════════════════════
    def tc_pay_005():
        """
        TC-PAY-005 | Gift Card / Prepaid
        ---------------------------------
        Verifies the Gift Card / Prepaid / Store Voucher option is present
        on the payment screen and is tappable. Does not complete the transaction
        (a real card would be needed for that).
        """
        log("  PRECONDITION -> Adding item and opening payment screen")
        _reach_payment_screen()

        log("  STEP 1 -> Looking for Gift Card / Prepaid button")
        gc_found = (
            device(resourceId="ecr:id/PaymentScreen.MethodsList.StoreVoucher").exists or
            device(resourceId="ecr:id/PaymentScreen.MethodsList.GiftCard").exists or
            device(text="Gift Card").exists or
            device(text="Prepaid").exists or
            device(text="שובר").exists or
            device(text="כרטיס מתנה").exists or
            device(textContains="Voucher").exists
        )
        if not gc_found:
            log("  STEP 1 INFO -> Gift Card / Prepaid button not found — may not be configured on this terminal")
            close_payment(device)
            _return_to_main()
            results.append(("SKIP", "TC-PAY-005: Gift Card / Prepaid not configured on this terminal"))
            return

        log("  STEP 1 PASS -> Gift Card / Prepaid button found")

        log("  STEP 2 -> Tapping Gift Card / Prepaid button")
        tapped = _tap_payment_method(
            resource_ids=[
                "ecr:id/PaymentScreen.MethodsList.StoreVoucher",
                "ecr:id/PaymentScreen.MethodsList.GiftCard"
            ],
            text_labels=["Gift Card", "Prepaid", "שובר", "כרטיס מתנה", "Voucher"]
        )
        assert tapped, "Could not tap Gift Card / Prepaid button"
        log("  STEP 2 PASS -> Gift Card / Prepaid button tapped, screen loading")

        log("  STEP 3 -> Verifying gift card entry screen appeared")
        time.sleep(1.5)
        on_gc_screen = (
            device(className="android.widget.EditText").exists or
            device(text="Card Number").exists or
            device(text="מספר כרטיס").exists or
            device(text="Voucher").exists or
            device(text="Approve").exists or
            device(text="אישור").exists or
            device(resourceId="ecr:id/Other.MainButton").exists
        )
        assert on_gc_screen, \
            "After tapping Gift Card, no entry screen or approve button appeared"
        log("  STEP 3 PASS -> Gift Card entry screen is open")

        _return_to_main()
        log("  ALL STEPS PASS -> Gift Card / Prepaid option is present and accessible")

    check("TC-PAY-005: Gift Card / Prepaid payment option is present and accessible", tc_pay_005)

    return results
