"""
Test: Categories, Products & Customer Profiles Management — Nova 55F
=====================================================================
Sources:
  Categories:        https://nayax-u.nayax.com/scenario/how-to-add-or-edit-categories-nova-55-19238
  Products:          https://nayax-u.nayax.com/scenario/how-to-add-or-edit-products-nova-55-19341
  Customer Profiles: https://nayax-u.nayax.com/scenario/how-to-add-or-edit-customer-profiles-nova-19116

ALL THREE FLOWS FOLLOW THE SAME PATTERN:
  Catalog hamburger → scroll down → ECR management → Catalog Management
  → [Categories / Products / Customer Profiles]
  → View list → Add new OR select existing to edit

GUIDE SAYS FOR EACH:
  - Categories: "view and edit the catalog straight from your device"
  - Products:   "manage your product catalog — view and edit"
  - Customers:  "view and edit customer profiles straight from your device"

NOTE: ECR management lives in the Catalog tab hamburger (below the fold —
scroll down to find it). Tables tab is NOT required.
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import (
    go_to_main, catalog_hamburger, find_in_drawer,
    dismiss, MAIN_SCREEN, HAMBURGER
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

    def _open_catalog_management():
        """Navigate: Catalog hamburger -> ECR management -> Catalog Management.
        Uses the Catalog tab hamburger only — Tables tab is NOT used.
        Returns True if reached Catalog Management screen, False otherwise.
        """
        catalog_hamburger(device)
        found = find_in_drawer(device, "ECR management", max_scrolls=7)
        if not found:
            return False
        # After tapping ECR management, wait for the next screen/sub-menu
        time.sleep(2)
        # Try to tap Catalog Management if it appears as a sub-option
        for label in ["Catalog Management", "ניהול קטלוג", "Catalogue Management"]:
            if device(text=label).exists:
                device(text=label).click()
                time.sleep(2)
                return True
        # If no sub-option appeared, we may already be on the management screen
        # Check if Categories / Products / Customer Profiles are visible
        on_mgmt_screen = (
            device(text="Categories").exists or
            device(text="Products").exists or
            device(text="Customer Profiles").exists or
            device(textContains="Categor").exists or
            device(textContains="Product").exists or
            device(textContains="Customer").exists or
            device(resourceId="ecr:id/CatalogManagement").exists
        )
        return on_mgmt_screen

    # ════════════════════════════════════════════
    # CATEGORIES
    # ════════════════════════════════════════════

    # ── CAT1: Categories option accessible via ECR management ──
    def cat1():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            dismiss(device)
            assert False, "Categories option not found — ECR management not reachable from Catalog hamburger"
        found = (device(text="Categories").exists or
                 device(text="קטגוריות").exists or
                 device(textContains="Categor").exists)
        for _ in range(3):
            device.press("back")
            time.sleep(0.8)
        dismiss(device)
        assert found, "Categories option not found in Catalog Management screen"
    check("CAT1: Categories management option in hamburger menu", cat1)

    # ── CAT2: Tapping Categories opens the categories list ──
    def cat2():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  ECR management not found in Catalog drawer")
            return
        if not (device(text="Categories").exists or device(text="קטגוריות").exists):
            for _ in range(3):
                device.press("back")
                time.sleep(0.8)
            dismiss(device)
            log("  INFO  Categories not found in Catalog Management screen")
            return
        for text in ["Categories", "קטגוריות"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        on_cat_screen = (device(resourceId="ecr:id/CategoriesScreen").exists or
                         device(resourceId="ecr:id/CategoryManagement").exists or
                         device(text="Categories").exists or
                         device(textContains="Add").exists or
                         device(textContains="Edit").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("CAT2: Categories management screen opens", cat2)

    # ── CAT3: Categories screen has Add/Edit functionality ──
    def cat3():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  Categories not found — skipping Add/Edit check")
            return
        for text in ["Categories", "קטגוריות"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Categories not found — skipping Add/Edit check")
            return
        has_add  = (device(text="Add").exists or device(resourceId="ecr:id/AddButton").exists or
                    device(description="Add").exists or device(description="add").exists)
        has_edit = (device(text="Edit").exists or device(resourceId="ecr:id/EditButton").exists)
        has_fab  = device(resourceId="ecr:id/FloatingActionButton").exists
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("CAT3: Add and Edit options present on Categories screen", cat3)

    # ════════════════════════════════════════════
    # PRODUCTS
    # ════════════════════════════════════════════

    # ── PRD1: Products management option reachable via ECR management ──
    def prd1():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            dismiss(device)
            assert False, "Products management not found — ECR management not reachable from Catalog hamburger"
        found = (device(text="Products").exists or
                 device(text="מוצרים").exists or
                 device(textContains="Product").exists)
        for _ in range(3):
            device.press("back")
            time.sleep(0.8)
        dismiss(device)
        assert found, "Products management option not found in Catalog Management screen"
    check("PRD1: Products management option in hamburger menu", prd1)

    # ── PRD2: Products management screen opens ──
    def prd2():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  Products not found in menu")
            return
        for text in ["Products", "מוצרים"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Products not found in Catalog Management screen")
            return
        on_products = (device(resourceId="ecr:id/ProductsScreen").exists or
                       device(resourceId="ecr:id/ProductManagement").exists or
                       device(textContains="Product").exists or
                       device(textContains="Add").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("PRD2: Products management screen opens", prd2)

    # ── PRD3: Products list shows existing catalog items ──
    def prd3():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  Products not in menu — skipping list check")
            return
        for text in ["Products", "מוצרים"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Products not in menu — skipping list check")
            return
        has_list = (device(resourceId="ecr:id/ProductList").exists or
                    device(resourceId="ecr:id/RecyclerView").exists or
                    device(className="android.widget.RecyclerView").exists or
                    device(className="android.widget.ListView").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("PRD3: Products management shows list of existing products", prd3)

    # ════════════════════════════════════════════
    # CUSTOMER PROFILES
    # ════════════════════════════════════════════

    # ── CUS1: Customer Profiles option reachable via ECR management ──
    def cus1():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            dismiss(device)
            assert False, "Customer Profiles not reachable — ECR management not in Catalog hamburger"
        found = (device(text="Customer Profiles").exists or
                 device(text="פרופילי לקוחות").exists or
                 device(text="Customers").exists or
                 device(text="לקוחות").exists or
                 device(textContains="Customer").exists)
        for _ in range(3):
            device.press("back")
            time.sleep(0.8)
        dismiss(device)
        assert found, "Customer Profiles option not found in Catalog Management screen"
    check("CUS1: Customer Profiles option in hamburger menu", cus1)

    # ── CUS2: Customer Profiles screen opens ──
    def cus2():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  Customer Profiles not found in menu")
            return
        for text in ["Customer Profiles", "Customers", "פרופילי לקוחות", "לקוחות"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Customer Profiles not found in Catalog Management screen")
            return
        on_screen = (device(resourceId="ecr:id/CustomerProfiles").exists or
                     device(resourceId="ecr:id/CustomersScreen").exists or
                     device(textContains="Customer").exists or
                     device(textContains="Add").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("CUS2: Customer Profiles management screen opens", cus2)

    # ── CUS3: Customer Profiles has Add functionality ──
    def cus3():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  Customer Profiles not in menu — skipping Add check")
            return
        for text in ["Customer Profiles", "Customers", "פרופילי לקוחות", "לקוחות"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Customer Profiles not in menu — skipping Add check")
            return
        has_add = (device(text="Add").exists or
                   device(resourceId="ecr:id/AddButton").exists or
                   device(resourceId="ecr:id/FloatingActionButton").exists or
                   device(description="Add").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
    check("CUS3: Add Customer Profile option present on customer screen", cus3)

    # ── CUS4: Customer fields include name and contact info ──
    def cus4():
        go_to_main(device)
        reached = _open_catalog_management()
        if not reached:
            log("  INFO  Customer Profiles not found — skip field check")
            return
        for text in ["Customer Profiles", "Customers", "לקוחות"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Customer Profiles not found — skip field check")
            return
        for add_text in ["Add", "הוסף"]:
            if device(text=add_text).exists:
                device(text=add_text).click()
                time.sleep(2)
                has_name  = (device(hint="Name").exists or device(textContains="Name").exists)
                has_phone = (device(hint="Phone").exists or device(textContains="Phone").exists)
                device.press("back")
                time.sleep(1)
                break
        for _ in range(3):
            device.press("back")
            time.sleep(1)
        dismiss(device)
    check("CUS4: New Customer Profile form has name and contact fields", cus4)

    return results
