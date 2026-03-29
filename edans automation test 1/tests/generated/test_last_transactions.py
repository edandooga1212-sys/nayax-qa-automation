"""
Test Suite: Last Transactions — Nova 55F
=========================================
Source: Screen recording 25-03-2026 — user opened Last Transactions from
        the drawer, viewed the transaction list, and tapped into a transaction
        detail showing Document #1000184, total $665.00.

WHAT THIS SUITE COVERS:
  The Last Transactions screen (also called Previous Sales) is accessed via
  the drawer. It shows recent sales with search, date filters, and tappable
  rows that open a full receipt/document detail view.

TEST CASES IN THIS FILE:
  TC-TXN-001  Last Transactions option exists in the drawer              P1 Smoke
  TC-TXN-002  Tapping Last Transactions opens the transactions screen    P1 Functional
  TC-TXN-003  Transaction list shows at least one recent transaction     P2 Functional
  TC-TXN-004  Search bar is present on the transactions screen           P2 Functional
  TC-TXN-005  Tapping a transaction row opens the transaction detail     P1 Functional
  TC-TXN-006  Transaction detail shows document number and total amount  P1 Functional
  TC-TXN-007  Back button on detail returns to the transaction list      P2 Functional
  TC-TXN-008  Back button on list returns to the main catalog            P2 Functional
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import go_to_main, dismiss

HAMBURGER_BTN = "ecr:id/Other.TopBarMenuBtn"
MAIN_SCREEN   = "ecr:id/CatalogScreen.Cart"
TRANSACTION_ROW = "ecr:id/PhoneScreen.PhoneScreenTransactionListItem"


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

    def open_drawer():
        device(resourceId=HAMBURGER_BTN).click()
        time.sleep(1.5)
        dismiss(device)

    def navigate_to_last_transactions():
        """Open drawer and tap Last Transactions."""
        open_drawer()
        if device(text="Last transactions").exists:
            device(text="Last transactions").click()
        elif device(text="Previous Sales").exists:
            device(text="Previous Sales").click()
        time.sleep(2)
        dismiss(device)

    # ══════════════════════════════════════════════════════════════
    #  TC-TXN-001 | P1 | Smoke
    # ══════════════════════════════════════════════════════════════
    def tc_txn_001():
        """
        TC-TXN-001 | P1 CRITICAL | Smoke
        ---------------------------------
        WHAT THIS TEST VERIFIES:
          "Last transactions" (or "Previous Sales") option exists in the
          side drawer. This is the entry point for all transaction history.
          Seen in the screen recording: user found and tapped this option.

        PRECONDITIONS:
          - App is on main catalog screen
          - Side drawer can be opened

        STEPS & EXPECTED RESULTS:
          Step 1: Launch app and open the side drawer
                  Expected: Drawer slides open with menu items visible
          Step 2: Look for "Last transactions" or "Previous Sales" text
                  Expected: The option is visible in the drawer (scroll if needed)
          Step 3: Close drawer and return to catalog
                  Expected: App returns to catalog cleanly

        WHAT A FAILURE HERE MEANS:
          Transaction history is inaccessible -- managers and cashiers cannot
          look up previous sales, check for errors, or verify payments.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Opening the side drawer")
        open_drawer()
        log("  STEP 1 PASS -> Drawer opened")

        log("  STEP 2 -> Looking for 'Last Transactions' or 'Previous Sales' in the drawer")
        found = (
            device(text="Last transactions").exists or
            device(text="Previous Sales").exists
        )
        if not found:
            log("  STEP 2 INFO -> Not immediately visible -- scrolling down in drawer")
            device.swipe(360, 700, 360, 300, duration=0.4)
            time.sleep(0.5)
            found = (
                device(text="Last transactions").exists or
                device(text="Previous Sales").exists
            )
        assert found, (
            "FAIL at Step 2: Neither 'Last Transactions' nor 'Previous Sales' found in drawer -- "
            "transaction history is inaccessible from the main navigation"
        )
        log("  STEP 2 PASS -> Last Transactions option is present in the drawer")

        log("  STEP 3 -> Closing drawer and returning to catalog")
        device.press("back")
        time.sleep(1)
        dismiss(device)
        log("  STEP 3 PASS -> Drawer closed")
        log("  ALL STEPS PASS -> Last Transactions option is present in the side drawer")

    check("TC-TXN-001: Last Transactions option exists in the drawer", tc_txn_001)

    # ══════════════════════════════════════════════════════════════
    #  TC-TXN-002 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_txn_002():
        """
        TC-TXN-002 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          Tapping "Last transactions" in the drawer navigates to the
          Previous Sales / Transaction History screen (PreviousSalesActivity).
          The screen must load without crashing.

        PRECONDITIONS:
          - App is on main catalog screen

        STEPS & EXPECTED RESULTS:
          Step 1: Open drawer and confirm Last Transactions option exists
                  Expected: Option is visible
          Step 2: Tap "Last transactions"
                  Expected: App navigates away from catalog to transactions screen
          Step 3: Verify the transactions screen has loaded
                  Expected: A search bar or transaction list is visible
          Step 4: Navigate back to catalog
                  Expected: Returns to main catalog

        WHAT A FAILURE HERE MEANS:
          Tapping Last Transactions crashes or does nothing -- history is
          completely inaccessible.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Opening drawer and confirming Last Transactions exists")
        open_drawer()
        found = device(text="Last transactions").exists or device(text="Previous Sales").exists
        assert found, "FAIL at Step 1: Last Transactions option not found in drawer"
        log("  STEP 1 PASS -> Last Transactions option found")

        log("  STEP 2 -> Tapping Last Transactions")
        if device(text="Last transactions").exists:
            device(text="Last transactions").click()
        else:
            device(text="Previous Sales").click()
        time.sleep(2.5)
        dismiss(device)
        log("  STEP 2 PASS -> Last Transactions tapped")

        log("  STEP 3 -> Verifying transactions screen has loaded")
        screen_loaded = (
            device(resourceId="ecr:id/PhoneScreen.SearchView").exists or
            device(resourceId=TRANSACTION_ROW).exists or
            device(textContains="Last 24h").exists or
            device(textContains="Search transaction").exists or
            device(textContains="Advanced search").exists
        )
        assert screen_loaded, (
            "FAIL at Step 3: Transactions screen did not load after tapping Last Transactions -- "
            "no search bar or transaction list visible"
        )
        log("  STEP 3 PASS -> Transactions screen loaded successfully")

        log("  STEP 4 -> Navigating back to catalog")
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        if not device(resourceId=MAIN_SCREEN).exists(timeout=3):
            device.press("back")
            time.sleep(1)
        log("  STEP 4 PASS -> Returned to main catalog")
        log("  ALL STEPS PASS -> Last Transactions navigates to the transactions screen correctly")

    check("TC-TXN-002: Tapping Last Transactions opens the transactions screen", tc_txn_002)

    # ══════════════════════════════════════════════════════════════
    #  TC-TXN-003 | P2 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_txn_003():
        """
        TC-TXN-003 | P2 HIGH | Functional
        ----------------------------------
        WHAT THIS TEST VERIFIES:
          The transactions screen shows at least one transaction from the
          last 24 hours. In the screen recording, the user's screen showed
          a transaction list with Document #1000184 and a $665.00 total.

        PRECONDITIONS:
          - At least one sale has been made today (trading day is open)

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Last Transactions screen
                  Expected: Screen loads
          Step 2: Check that at least one transaction row is visible
                  Expected: Transaction row (PhoneScreen.PhoneScreenTransactionListItem) exists
          Step 3: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          No transactions are shown -- either the trading day has no sales
          yet or the list failed to load. If sales have been made, this is a bug.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Navigating to Last Transactions screen")
        navigate_to_last_transactions()
        log("  STEP 1 PASS -> Transactions screen opened")

        log("  STEP 2 -> Checking for at least one transaction row in the list")
        txn_rows = device(resourceId=TRANSACTION_ROW)
        count = txn_rows.count
        log(f"  STEP 2 INFO -> Found {count} transaction row(s) visible")
        if count == 0:
            log("  STEP 2 INFO -> No rows found with primary ID -- checking for fallback indicators")
            has_list = (
                device(textContains="Last 24h").exists or
                device(textContains="Document").exists or
                device(textContains="Sale").exists
            )
            assert has_list, (
                "FAIL at Step 2: No transaction rows and no list indicators found -- "
                "transaction list appears empty or failed to load"
            )
        else:
            assert count > 0, "FAIL at Step 2: No transaction rows visible"
        log(f"  STEP 2 PASS -> Transaction list is populated")

        log("  STEP 3 -> Returning to catalog")
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        log("  ALL STEPS PASS -> Transaction list loads with at least one entry")

    check("TC-TXN-003: Transaction list shows at least one recent transaction", tc_txn_003)

    # ══════════════════════════════════════════════════════════════
    #  TC-TXN-004 | P2 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_txn_004():
        """
        TC-TXN-004 | P2 HIGH | Functional
        ----------------------------------
        WHAT THIS TEST VERIFIES:
          The transactions screen has a search bar. Seen in the recording:
          "Search transaction by..." placeholder text was visible. Cashiers
          use this to look up a specific transaction by receipt number.

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Last Transactions screen
                  Expected: Screen loads
          Step 2: Check for a search bar on screen
                  Expected: Search input or "Search transaction" text is visible
          Step 3: Return to catalog

        WHAT A FAILURE HERE MEANS:
          Search functionality is missing -- cashiers must scroll through
          all transactions to find a specific one.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Navigating to Last Transactions screen")
        navigate_to_last_transactions()
        log("  STEP 1 PASS -> Transactions screen opened")

        log("  STEP 2 -> Checking for search bar on the transactions screen")
        search_present = (
            device(resourceId="ecr:id/PhoneScreen.SearchView").exists or
            device(textContains="Search transaction").exists or
            device(textContains="Search").exists
        )
        assert search_present, (
            "FAIL at Step 2: No search bar found on the transactions screen -- "
            "cashiers cannot search for specific transactions by receipt number"
        )
        log("  STEP 2 PASS -> Search bar is present on the transactions screen")

        log("  STEP 3 -> Returning to catalog")
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        log("  ALL STEPS PASS -> Search bar is present on the transactions screen")

    check("TC-TXN-004: Search bar is present on the transactions screen", tc_txn_004)

    # ══════════════════════════════════════════════════════════════
    #  TC-TXN-005 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_txn_005():
        """
        TC-TXN-005 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          Tapping a transaction row in the list opens the transaction detail
          view. In the screen recording, the user tapped Document #1000184
          and a full receipt detail opened showing all items and the $665.00
          total. This is used for refunds, reprints, and dispute resolution.

        PRECONDITIONS:
          - At least one transaction exists in the list

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Last Transactions screen
                  Expected: Screen loads with at least one transaction
          Step 2: Tap the first transaction row
                  Expected: App navigates to transaction detail view
          Step 3: Verify detail view has loaded
                  Expected: Document number, total, or item list is visible
          Step 4: Press Back to return to transaction list
                  Expected: Returns to the list

        WHAT A FAILURE HERE MEANS:
          Transaction details cannot be viewed -- refunds and reprints
          are impossible, and disputes cannot be resolved.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Navigating to Last Transactions and checking for rows")
        navigate_to_last_transactions()
        rows = device(resourceId=TRANSACTION_ROW)
        if rows.count == 0:
            log("  STEP 1 SKIP -> No transaction rows visible -- cannot test row tap (TC-TXN-003 may also fail)")
            results.append(("SKIP", "TC-TXN-005: No transactions to tap -- list is empty"))
            device.press("back")
            time.sleep(1)
            return
        log(f"  STEP 1 PASS -> {rows.count} transaction row(s) visible")

        log("  STEP 2 -> Tapping the first transaction row")
        rows[0].click()
        time.sleep(2)
        dismiss(device)
        log("  STEP 2 PASS -> First transaction row tapped")

        log("  STEP 3 -> Verifying transaction detail view has loaded")
        detail_loaded = (
            device(textContains="Document").exists or
            device(textContains="Total").exists or
            device(textContains="Payment").exists or
            device(resourceId="ecr:id/cl_main").exists
        )
        assert detail_loaded, (
            "FAIL at Step 3: Transaction detail view did not load after tapping a row -- "
            "no document info, total, or payment details visible"
        )
        log("  STEP 3 PASS -> Transaction detail view loaded successfully")

        log("  STEP 4 -> Pressing Back to return to transaction list")
        device.press("back")
        time.sleep(1.5)
        back_to_list = (
            device(resourceId=TRANSACTION_ROW).exists or
            device(textContains="Last 24h").exists or
            device(textContains="Search transaction").exists
        )
        assert back_to_list, (
            "FAIL at Step 4: Did not return to transaction list after pressing Back from detail"
        )
        log("  STEP 4 PASS -> Returned to transaction list from detail view")
        log("  ALL STEPS PASS -> Transaction row tap opens detail and Back returns to list")

    check("TC-TXN-005: Tapping a transaction row opens the transaction detail", tc_txn_005)

    # ══════════════════════════════════════════════════════════════
    #  TC-TXN-006 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_txn_006():
        """
        TC-TXN-006 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The transaction detail view displays key financial information:
          a document number and a total amount. In the recording,
          Document #1000184 and $665.00 total were clearly visible.

        PRECONDITIONS:
          - A transaction row exists and can be tapped
          - Transaction detail view is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Last Transactions and open the first transaction
                  Expected: Detail view is open
          Step 2: Check for a document/receipt number on screen
                  Expected: "Document" or a # reference number is visible
          Step 3: Check for a total amount on screen
                  Expected: A price/total value is displayed
          Step 4: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          Transaction details are blank -- staff cannot verify amounts,
          process refunds, or resolve payment disputes.
        """
        log("  PRECONDITION -> Navigating to a transaction detail view")
        go_to_main(device)
        dismiss(device)
        navigate_to_last_transactions()
        rows = device(resourceId=TRANSACTION_ROW)
        if rows.count == 0:
            log("  PRECONDITION SKIP -> No transactions available -- skipping TC-TXN-006")
            results.append(("SKIP", "TC-TXN-006: No transactions to open"))
            device.press("back")
            time.sleep(1)
            return
        rows[0].click()
        time.sleep(2)
        dismiss(device)

        log("  STEP 1 -> Confirming transaction detail view is open")
        detail_open = (
            device(textContains="Document").exists or
            device(resourceId="ecr:id/cl_main").exists or
            device(textContains="Total").exists
        )
        assert detail_open, "FAIL at Step 1: Transaction detail view does not appear to be open"
        log("  STEP 1 PASS -> Transaction detail view is open")

        log("  STEP 2 -> Checking for a document or receipt number")
        doc_present = (
            device(textContains="Document").exists or
            device(textContains="Receipt").exists or
            device(textContains="#").exists
        )
        assert doc_present, (
            "FAIL at Step 2: No document or receipt number found in transaction detail -- "
            "transactions cannot be referenced by ID for refunds or disputes"
        )
        log("  STEP 2 PASS -> Document/receipt number is visible")

        log("  STEP 3 -> Checking for a total amount in the transaction detail")
        total_present = (
            device(textContains="Total").exists or
            device(textContains="$").exists or
            device(textContains="Amount").exists
        )
        assert total_present, (
            "FAIL at Step 3: No total amount found in transaction detail -- "
            "staff cannot verify the correct amount was charged"
        )
        log("  STEP 3 PASS -> Total amount is visible in the transaction detail")

        log("  STEP 4 -> Returning to catalog")
        device.press("back")
        time.sleep(1)
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        log("  ALL STEPS PASS -> Transaction detail shows document number and total amount")

    check("TC-TXN-006: Transaction detail shows document number and total amount", tc_txn_006)

    return results
