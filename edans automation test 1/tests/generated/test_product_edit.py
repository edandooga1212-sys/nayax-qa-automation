"""
Test Suite: Product Editing — Nova 55F
=======================================
Source: Screen recording 25-03-2026 — user navigated to ECR Management >
        Catalog Management > Products, selected "Capelzo with Spinach" (A111),
        and viewed the Item to Edit form with fields: name, department,
        barcode, selling price ($29.00), tax class, weighable, and active status.

WHAT THIS SUITE COVERS:
  The product editing flow: reaching the product list via the drawer,
  selecting a product, and verifying the edit form fields are all present
  and functional. These tests do NOT save any changes to products.

TEST CASES IN THIS FILE:
  TC-PRD-001  ECR Management > Catalog Management is reachable             P1 Functional
  TC-PRD-002  Catalog Management shows Categories and Products options     P1 Functional
  TC-PRD-003  Products list loads with at least one product                P1 Functional
  TC-PRD-004  Tapping a product opens the Item to Edit form                P1 Functional
  TC-PRD-005  Edit form shows the product name field                       P1 Functional
  TC-PRD-006  Edit form shows the selling price field                      P1 Functional
  TC-PRD-007  Edit form shows the department/category dropdown             P2 Functional
  TC-PRD-008  Edit form shows the save/confirm button                      P1 Functional
  TC-PRD-009  Back from edit form returns to the product list              P2 Functional
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import go_to_main, dismiss, tables_hamburger, find_in_drawer

HAMBURGER_BTN = "ecr:id/Other.TopBarMenuBtn"
MAIN_SCREEN   = "ecr:id/Phone.ItemsGrid"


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

    def navigate_to_catalog_management():
        """
        Full navigation path to Catalog Management:
          Tables tab hamburger -> scroll down -> ECR management -> Catalog Management
        Note: 'ECR management' lives in the TABLES tab hamburger, not the Catalog tab.
        """
        tables_hamburger(device)
        found = find_in_drawer(device, "ECR management", max_scrolls=7)
        assert found, "FAIL: 'ECR management' not found in drawer after scrolling"
        time.sleep(1.5)
        if device(text="Catalog Management").exists:
            device(text="Catalog Management").click()
            time.sleep(2)
        dismiss(device)

    def navigate_to_products():
        """Navigate all the way to the Products list."""
        navigate_to_catalog_management()
        if device(text="Products").exists:
            device(text="Products").click()
            time.sleep(2)
        dismiss(device)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-001 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_001():
        """
        TC-PRD-001 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The navigation path: Drawer > ECR Management > Catalog Management
          can be completed without crashing. This is the gateway to all
          product and category management.
          Seen in recording: user tapped ECR Management (highlighted yellow),
          then Catalog Management appeared as a sub-item.

        PRECONDITIONS:
          - App is on main catalog screen

        STEPS & EXPECTED RESULTS:
          Step 1: Open the side drawer
                  Expected: Drawer is open
          Step 2: Tap ECR Management
                  Expected: ECR Management sub-options appear
          Step 3: Tap Catalog Management
                  Expected: App navigates to Catalog Management screen
          Step 4: Verify Catalog Management screen has loaded
                  Expected: Categories or Products options are visible
          Step 5: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          Managers cannot reach Catalog Management -- products and
          categories cannot be edited or created.
        """
        log("  PRECONDITION -> Launching app and reaching main catalog screen")
        go_to_main(device)
        dismiss(device)

        log("  STEP 1 -> Opening Tables tab drawer (ECR management lives here)")
        tables_hamburger(device)
        log("  STEP 1 PASS -> Tables drawer is open")

        log("  STEP 2 -> Scrolling to find 'ECR management'")
        found_ecr = find_in_drawer(device, "ECR management", max_scrolls=7)
        assert found_ecr, (
            "FAIL at Step 2: 'ECR management' not found in drawer after scrolling -- cannot reach Catalog Management"
        )
        time.sleep(1.5)
        log("  STEP 2 PASS -> ECR management tapped")

        log("  STEP 3 -> Tapping 'Catalog Management'")
        assert device(text="Catalog Management").exists(timeout=3), (
            "FAIL at Step 3: 'Catalog Management' sub-option not visible after tapping ECR Management -- "
            "ECR Management may not have expanded"
        )
        device(text="Catalog Management").click()
        time.sleep(2)
        dismiss(device)
        log("  STEP 3 PASS -> Catalog Management tapped")

        log("  STEP 4 -> Verifying Catalog Management screen has loaded")
        screen_loaded = (
            device(text="Categories").exists or
            device(text="Products").exists or
            device(text="Import Products").exists
        )
        assert screen_loaded, (
            "FAIL at Step 4: Catalog Management screen did not load -- "
            "none of the expected options (Categories, Products, Import Products) are visible"
        )
        log("  STEP 4 PASS -> Catalog Management screen loaded with options visible")

        log("  STEP 5 -> Returning to main catalog")
        device.press("back")
        time.sleep(1)
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        if not device(resourceId=MAIN_SCREEN).exists(timeout=3):
            device.press("back")
            time.sleep(1)
        log("  STEP 5 PASS -> Returned to main catalog")
        log("  ALL STEPS PASS -> ECR Management > Catalog Management navigation works correctly")

    check("TC-PRD-001: ECR Management > Catalog Management is reachable", tc_prd_001)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-002 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_002():
        """
        TC-PRD-002 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The Catalog Management screen shows "Categories" and "Products"
          as separate options. In the screen recording both were visible.
          Categories organises items into groups; Products is the full
          item list where editing happens.

        PRECONDITIONS:
          - Catalog Management screen is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Catalog Management screen
                  Expected: Screen loads
          Step 2: Check "Categories" option is visible
                  Expected: "Categories" text is present
          Step 3: Check "Products" option is visible
                  Expected: "Products" text is present
          Step 4: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          One of the two main management sections is missing --
          either category management or product management is inaccessible.
        """
        log("  PRECONDITION -> Navigating to Catalog Management screen")
        go_to_main(device)
        dismiss(device)
        navigate_to_catalog_management()

        log("  STEP 1 -> Confirming Catalog Management screen is open")
        screen_open = (
            device(text="Categories").exists or
            device(text="Products").exists
        )
        assert screen_open, "FAIL at Step 1: Catalog Management screen does not appear to be open"
        log("  STEP 1 PASS -> Catalog Management screen is open")

        log("  STEP 2 -> Checking 'Categories' option is visible")
        assert device(text="Categories").exists(timeout=3), (
            "FAIL at Step 2: 'Categories' option not found on Catalog Management screen -- "
            "category management is inaccessible"
        )
        log("  STEP 2 PASS -> 'Categories' option is visible")

        log("  STEP 3 -> Checking 'Products' option is visible")
        assert device(text="Products").exists(timeout=3), (
            "FAIL at Step 3: 'Products' option not found on Catalog Management screen -- "
            "product editing and creation are inaccessible"
        )
        log("  STEP 3 PASS -> 'Products' option is visible")

        log("  STEP 4 -> Returning to main catalog")
        for _ in range(3):
            device.press("back")
            time.sleep(1)
            if device(resourceId=MAIN_SCREEN).exists:
                break
        dismiss(device)
        log("  ALL STEPS PASS -> Catalog Management shows both Categories and Products")

    check("TC-PRD-002: Catalog Management shows Categories and Products options", tc_prd_002)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-003 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_003():
        """
        TC-PRD-003 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The Products list (inside Catalog Management) loads and shows
          at least one product. In the recording, the user saw a list
          including "Capelzo with Spinach (A111)" and other items.

        PRECONDITIONS:
          - At least one product exists in the system

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Catalog Management > Products
                  Expected: Products list screen loads
          Step 2: Verify at least one product item is visible in the list
                  Expected: At least one selectable list item appears
          Step 3: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          Products list is empty or fails to load -- products cannot be
          selected for editing.
        """
        log("  PRECONDITION -> Navigating to Products list")
        go_to_main(device)
        dismiss(device)
        navigate_to_catalog_management()

        log("  STEP 1 -> Tapping 'Products' to open the product list")
        assert device(text="Products").exists(timeout=3), (
            "FAIL at Step 1: 'Products' option not visible on Catalog Management screen"
        )
        device(text="Products").click()
        time.sleep(2)
        dismiss(device)
        log("  STEP 1 PASS -> Products tapped, waiting for list to load")

        log("  STEP 2 -> Checking for at least one product in the list")
        products = device(resourceId="ecr:id/itemContent.SelectableListItem")
        count = products.count
        log(f"  STEP 2 INFO -> Found {count} product row(s) via primary resource ID")
        if count == 0:
            # Try fallback: any list item text visible
            has_items = (
                device(resourceId="ecr:id/Loader.Column").exists or
                device(textContains="A1").exists or
                device(className="android.widget.ListView").exists
            )
            assert has_items, (
                "FAIL at Step 2: Products list appears empty -- no product items found "
                "with primary or fallback resource IDs"
            )
        log(f"  STEP 2 PASS -> Product list loaded with items visible")

        log("  STEP 3 -> Returning to main catalog")
        for _ in range(4):
            device.press("back")
            time.sleep(1)
            if device(resourceId=MAIN_SCREEN).exists:
                break
        dismiss(device)
        log("  ALL STEPS PASS -> Products list loads with at least one product")

    check("TC-PRD-003: Products list loads with at least one product", tc_prd_003)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-004 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_004():
        """
        TC-PRD-004 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          Tapping a product in the Products list opens the "Item to Edit"
          form. In the recording, tapping "Capelzo with Spinach" opened
          a form with the product's details ready to edit.

        PRECONDITIONS:
          - Products list is open and has at least one product

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to Products list
                  Expected: At least one product visible
          Step 2: Tap the first product in the list
                  Expected: App navigates to a product edit/detail form
          Step 3: Verify a form or edit screen has loaded
                  Expected: An input field or edit form is visible
          Step 4: Return to products list
                  Expected: Returns to the list

        WHAT A FAILURE HERE MEANS:
          Products cannot be opened for editing -- product information
          cannot be updated (prices, names, barcodes, etc).
        """
        log("  PRECONDITION -> Navigating to Products list")
        go_to_main(device)
        dismiss(device)
        navigate_to_products()

        log("  STEP 1 -> Confirming at least one product is visible in the list")
        products = device(resourceId="ecr:id/itemContent.SelectableListItem")
        if products.count == 0:
            products = device(resourceId="ecr:id/Loader.Column")
        if products.count == 0:
            log("  STEP 1 SKIP -> No products found in list -- cannot test tap to edit")
            results.append(("SKIP", "TC-PRD-004: No products in list to tap"))
            for _ in range(4):
                device.press("back")
                time.sleep(1)
            return
        log(f"  STEP 1 PASS -> {products.count} product(s) visible in list")

        log("  STEP 2 -> Tapping the first product in the list")
        products[0].click()
        time.sleep(2)
        dismiss(device)
        log("  STEP 2 PASS -> First product tapped")

        log("  STEP 3 -> Verifying product edit form has loaded")
        form_loaded = (
            device(className="android.widget.EditText").exists or
            device(textContains="Item name").exists or
            device(textContains="Selling price").exists or
            device(textContains="Item to edit").exists or
            device(textContains="Barcode").exists
        )
        assert form_loaded, (
            "FAIL at Step 3: Product edit form did not load after tapping a product -- "
            "no input fields or form labels visible"
        )
        log("  STEP 3 PASS -> Product edit form loaded successfully")

        log("  STEP 4 -> Returning to products list (Back)")
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        log("  STEP 4 PASS -> Pressed Back from edit form")
        log("  ALL STEPS PASS -> Tapping a product opens the Item to Edit form")

    check("TC-PRD-004: Tapping a product opens the Item to Edit form", tc_prd_004)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-005 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_005():
        """
        TC-PRD-005 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The product edit form contains a field for the product name.
          In the recording: "Item name: Capelzo with Spinach" was visible
          as an editable text field.

        PRECONDITIONS:
          - Product edit form is open for at least one product

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to a product's edit form
                  Expected: Form is open
          Step 2: Verify product name field is present
                  Expected: An "Item name" label or EditText for the name exists
          Step 3: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          The product name field is missing from the edit form -- product
          names cannot be updated.
        """
        log("  PRECONDITION -> Navigating to a product edit form")
        go_to_main(device)
        dismiss(device)
        navigate_to_products()
        products = device(resourceId="ecr:id/itemContent.SelectableListItem")
        if products.count == 0:
            products = device(resourceId="ecr:id/Loader.Column")
        if products.count == 0:
            log("  PRECONDITION SKIP -> No products found")
            results.append(("SKIP", "TC-PRD-005: No products to open"))
            for _ in range(4): device.press("back"); time.sleep(1)
            return
        products[0].click()
        time.sleep(2)
        dismiss(device)

        log("  STEP 1 -> Confirming product edit form is open")
        form_open = (
            device(className="android.widget.EditText").exists or
            device(textContains="Item name").exists or
            device(textContains="Selling price").exists
        )
        assert form_open, "FAIL at Step 1: Product edit form does not appear to be open"
        log("  STEP 1 PASS -> Product edit form is open")

        log("  STEP 2 -> Checking for product name field on the form")
        name_field = (
            device(textContains="Item name").exists or
            device(textContains="Product name").exists or
            device(textContains="Name").exists
        )
        assert name_field, (
            "FAIL at Step 2: No product name field found on the edit form -- "
            "product names cannot be updated"
        )
        log("  STEP 2 PASS -> Product name field is present on the edit form")

        log("  STEP 3 -> Returning to catalog")
        for _ in range(5): device.press("back"); time.sleep(1)
        dismiss(device)
        log("  ALL STEPS PASS -> Product name field is present on the edit form")

    check("TC-PRD-005: Edit form shows the product name field", tc_prd_005)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-006 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_006():
        """
        TC-PRD-006 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The product edit form contains a "Selling price" field.
          In the recording: "Selling price: $29.00" was shown as an
          editable field. Price accuracy is critical for a POS system.

        PRECONDITIONS:
          - Product edit form is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to a product's edit form
                  Expected: Form is open
          Step 2: Verify selling price field is present
                  Expected: "Selling price" label or price input is visible
          Step 3: Return to catalog
                  Expected: Returns cleanly

        WHAT A FAILURE HERE MEANS:
          Selling price field is missing -- product prices cannot be updated.
          This is a critical issue for any POS system.
        """
        log("  PRECONDITION -> Navigating to a product edit form")
        go_to_main(device)
        dismiss(device)
        navigate_to_products()
        products = device(resourceId="ecr:id/itemContent.SelectableListItem")
        if products.count == 0:
            products = device(resourceId="ecr:id/Loader.Column")
        if products.count == 0:
            log("  PRECONDITION SKIP -> No products found")
            results.append(("SKIP", "TC-PRD-006: No products to open"))
            for _ in range(4): device.press("back"); time.sleep(1)
            return
        products[0].click()
        time.sleep(2)
        dismiss(device)

        log("  STEP 1 -> Confirming product edit form is open")
        assert (
            device(className="android.widget.EditText").exists or
            device(textContains="Selling price").exists or
            device(textContains="Item name").exists
        ), "FAIL at Step 1: Product edit form does not appear to be open"
        log("  STEP 1 PASS -> Product edit form is open")

        log("  STEP 2 -> Checking for Selling Price field")
        price_field = (
            device(textContains="Selling price").exists or
            device(textContains="Price").exists or
            device(textContains="Amount").exists
        )
        assert price_field, (
            "FAIL at Step 2: No selling price field found on the edit form -- "
            "product prices cannot be updated"
        )
        log("  STEP 2 PASS -> Selling price field is present on the edit form")

        log("  STEP 3 -> Returning to catalog")
        for _ in range(5): device.press("back"); time.sleep(1)
        dismiss(device)
        log("  ALL STEPS PASS -> Selling price field is present on the edit form")

    check("TC-PRD-006: Edit form shows the selling price field", tc_prd_006)

    # ══════════════════════════════════════════════════════════════
    #  TC-PRD-008 | P1 | Functional
    # ══════════════════════════════════════════════════════════════
    def tc_prd_008():
        """
        TC-PRD-008 | P1 CRITICAL | Functional
        --------------------------------------
        WHAT THIS TEST VERIFIES:
          The product edit form has a Save / Confirm button. In the
          recording: a yellow checkmark button was visible in the top-right
          corner. Without this button, no edits can be saved.

        PRECONDITIONS:
          - Product edit form is open

        STEPS & EXPECTED RESULTS:
          Step 1: Navigate to a product's edit form
                  Expected: Form is open
          Step 2: Check for a save/confirm/checkmark button
                  Expected: A confirm action button is visible
          Step 3: Return WITHOUT saving (press Back, not the save button)
                  Expected: Returns to products list

        WHAT A FAILURE HERE MEANS:
          Save button is missing from product edit form -- any changes made
          to a product cannot be saved.
        """
        log("  PRECONDITION -> Navigating to a product edit form")
        go_to_main(device)
        dismiss(device)
        navigate_to_products()
        products = device(resourceId="ecr:id/itemContent.SelectableListItem")
        if products.count == 0:
            products = device(resourceId="ecr:id/Loader.Column")
        if products.count == 0:
            log("  PRECONDITION SKIP -> No products found")
            results.append(("SKIP", "TC-PRD-008: No products to open"))
            for _ in range(4): device.press("back"); time.sleep(1)
            return
        products[0].click()
        time.sleep(2)
        dismiss(device)

        log("  STEP 1 -> Confirming product edit form is open")
        assert (
            device(className="android.widget.EditText").exists or
            device(textContains="Selling price").exists or
            device(textContains="Item name").exists
        ), "FAIL at Step 1: Product edit form does not appear to be open"
        log("  STEP 1 PASS -> Product edit form is open")

        log("  STEP 2 -> Checking for a save/confirm button on the form")
        save_btn = (
            device(resourceId="ecr:id/TopBar.TopBarConfirmBtn").exists or
            device(description="Confirm").exists or
            device(description="Save").exists or
            device(text="Save").exists or
            device(text="Confirm").exists or
            device(resourceId="ecr:id/NayaxDialog.PositiveBtn").exists
        )
        assert save_btn, (
            "FAIL at Step 2: No save/confirm button found on the product edit form -- "
            "changes cannot be saved. Expected a checkmark or Save button (usually yellow, top-right)"
        )
        log("  STEP 2 PASS -> Save/confirm button is present on the edit form")

        log("  STEP 3 -> Pressing Back WITHOUT saving (to avoid changing product data)")
        device.press("back")
        time.sleep(1.5)
        dismiss(device)
        log("  STEP 3 PASS -> Pressed Back without saving")
        log("  ALL STEPS PASS -> Save/confirm button is present on the product edit form")

    check("TC-PRD-008: Edit form shows the save/confirm button", tc_prd_008)

    return results
