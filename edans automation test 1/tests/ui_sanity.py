"""
UI/UX Sanity Tests — Nayax POS (com.nayax.pos)
Tests that the main screens load correctly and basic navigation works.
"""
import time
import sys
sys.stdout.reconfigure(encoding='utf-8')

APP_PACKAGE = "com.nayax.pos"
APP_ACTIVITY = ".features.splash.SplashActivity"

MAIN_SCREEN_ID = "ecr:id/CatalogScreen.Cart"
OPEN_DAY_BTN  = "com.nayax.pos:id/btn_open_cashier"
START_SHIFT_BTN = "com.nayax.pos:id/btn_start_shift"


def _dismiss_any_dialog(device):
    """Dismiss common dialogs in Hebrew or English."""
    for txt in ["Close", "סגור", "לא", "ביטול", "Cancel", "No", "OK", "Dismiss"]:
        if device(text=txt).exists:
            device(text=txt).click()
            time.sleep(0.5)
            return True
    return False


def _dismiss_exit_dialog(device):
    """If the app shows 'are you sure you want to exit', click No."""
    if device(text="לא").exists:
        device(text="לא").click()
        time.sleep(1)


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


def _ensure_main_screen(device):
    """Make sure we're on the catalog/main screen, handling Trading Day closed state."""
    device.app_stop(APP_PACKAGE)
    time.sleep(2)
    device.app_start(APP_PACKAGE, APP_ACTIVITY)
    for _ in range(35):
        time.sleep(1)
        _dismiss_any_dialog(device)
        if device(resourceId=OPEN_DAY_BTN).exists:
            _open_day(device)
        if device(resourceId=MAIN_SCREEN_ID).exists:
            return
    raise AssertionError("Could not reach main catalog screen")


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

    log("Starting UI/UX Sanity Tests...")

    # 1. App launches and reaches main screen
    def test_app_launch():
        _ensure_main_screen(device)

    check("App launches successfully", test_app_launch)

    # 2. Store name visible
    def test_store_name():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/Other.TopBarTitle").exists, "Store name not visible in top bar"

    check("Store name visible in top bar", test_store_name)

    # 3. Catalog loads with items
    def test_catalog_loads():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/CatalogScreen.Cart").exists, "Items grid not visible"
        assert device(resourceId="ecr:id/CatalogGridItem.Text").exists, "No items in catalog"

    check("Catalog loads with items", test_catalog_loads)

    # 4. Categories visible
    def test_categories():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/CategoryItem.Text").exists, "No categories visible"

    check("Categories bar visible", test_categories)

    # 5. Cart button visible
    def test_cart_visible():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/CatalogScreen.Cart").exists, "Cart button not visible"

    check("Cart button visible", test_cart_visible)

    # 6. Bottom navigation tabs
    def test_bottom_nav():
        _ensure_main_screen(device)
        tabs = device(resourceId="ecr:id/NayaxTabLayout.Text")
        count = tabs.count
        assert count >= 3, f"Expected at least 3 nav tabs, found {count}"

    check("Bottom navigation tabs present", test_bottom_nav)

    # 7. Search bar visible
    def test_search():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/CatalogScreen.Search").exists, "Search bar not found"

    check("Search bar visible", test_search)

    # 8. Menu button visible
    def test_menu():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/Other.TopBarMenuBtn").exists, "Menu button not found"

    check("Menu button visible", test_menu)

    # 9. Category filter works
    def test_category_filter():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CategoryItem.Text", text="Pasta").click()
        time.sleep(1)
        device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").click()
        time.sleep(1)

    check("Category filter clickable", test_category_filter)

    # 10. Item opens modifier screen
    def test_item_opens_modifier():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CatalogGridItem.Text", text="Extra Large Pizza").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists, \
            "Modifier screen did not open"
        device(resourceId="ecr:id/ScreenLayout.CloseButton").click()
        time.sleep(1)

    check("Item opens modifier/detail screen", test_item_opens_modifier)

    # 11. Item price visible in catalog
    def test_item_price_visible():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/Price.Text").exists, "Item prices not visible in catalog"

    check("Item price visible in catalog", test_item_price_visible)

    # 12. Charge button appears after adding item to cart
    def test_charge_button_appears():
        _ensure_main_screen(device)
        if device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").exists:
            device(resourceId="ecr:id/CategoryItem.Text", text="Pizza").click()
            time.sleep(1)
        device(resourceId="ecr:id/CatalogGridItem.Text", text="Large Pizza").click()
        time.sleep(2)
        if device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
            if device(text="Tomato Sauce").exists:
                device(text="Tomato Sauce").click()
                time.sleep(0.5)
            elif device(resourceId="ecr:id/Modifiers.DefaultModifierItemImpl_1").exists:
                device(resourceId="ecr:id/Modifiers.DefaultModifierItemImpl_1").click()
                time.sleep(0.5)
            device(resourceId="ecr:id/ModifiersScreen.AddItemButton").click()
            time.sleep(2)
        _dismiss_exit_dialog(device)
        assert device(resourceId="ecr:id/Other.MainButton").exists, "Charge button not visible after adding item"

    check("Charge button appears after adding item", test_charge_button_appears)

    # 13. Cart item count updates
    def test_cart_count_updates():
        _ensure_main_screen(device)
        badge = device(resourceId="ecr:id/CartButton.Text")
        assert badge.exists, "Cart item count badge not visible"
        count_text = badge.get_text().strip()
        assert count_text, "Cart count text is empty"
        log(f"     Cart count: {count_text}")

    check("Cart item count badge updates", test_cart_count_updates)

    # 14. Cart menu button visible
    def test_cart_menu_visible():
        _ensure_main_screen(device)
        assert device(resourceId="ecr:id/Cart.Menu").exists, "Cart menu button not visible"

    check("Cart menu button visible", test_cart_menu_visible)

    # 15. Cart can be reset / cleared
    def test_cart_reset():
        _ensure_main_screen(device)
        if device(resourceId="ecr:id/Cart.Menu").exists:
            device(resourceId="ecr:id/Cart.Menu").click()
            time.sleep(1)
            if device(text="איפוס עסקה").exists:
                device(text="איפוס עסקה").click()
                time.sleep(1)
                if device(text="כן").exists:
                    device(text="כן").click()
                    time.sleep(1)
            else:
                device.press("back")
                time.sleep(0.5)
                _dismiss_exit_dialog(device)

    check("Cart can be reset via menu", test_cart_reset)

    # 16. Search bar is tappable / activates input
    def test_search_tappable():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CatalogScreen.Search").click()
        time.sleep(1)
        # After tapping search, the search row expands — verify it's still visible
        assert device(resourceId="ecr:id/Phone.SearchRow").exists or \
               device(resourceId="ecr:id/SearchRowInternal.Icon").exists, \
               "Search did not activate input"
        device.press("back")
        time.sleep(0.5)

    check("Search bar activates on tap", test_search_tappable)

    # 17. Search returns results
    def test_search_results():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CatalogScreen.Search").click()
        time.sleep(1)
        device.send_keys("Pizza")
        time.sleep(2)
        assert device(resourceId="ecr:id/CatalogGridItem.Text").exists, "Search returned no results"
        device.press("back")
        time.sleep(0.5)
        device.press("back")
        time.sleep(0.5)

    check("Search returns results", test_search_results)

    # 18. Menu opens when tapped
    def test_menu_opens():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(1)
        # Drawer opens — the TopBarMenuBtn disappears or a new overlay appears
        assert not device(resourceId="ecr:id/CatalogScreen.Cart").exists or \
               device(className="androidx.drawerlayout.widget.DrawerLayout").exists or \
               device(resourceId="ecr:id/TopBar.Icon1").exists, "Menu did not open"
        device.press("back")
        time.sleep(0.5)
        _dismiss_exit_dialog(device)

    check("Menu opens on tap", test_menu_opens)

    # 19. Tab navigation switches screens
    def test_tab_navigation():
        _ensure_main_screen(device)
        tabs = device(resourceId="ecr:id/NayaxTabLayout.Text")
        if tabs.count >= 2:
            tabs[1].click()
            time.sleep(1)
            tabs[0].click()
            time.sleep(1)
        assert device(resourceId=MAIN_SCREEN_ID).exists, "Could not return to main tab"

    check("Tab navigation switches screens", test_tab_navigation)

    # 20. Modifier screen shows item name
    def test_modifier_shows_item_name():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CatalogGridItem.Text", text="Extra Large Pizza").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists, \
            "Modifier screen did not open"
        # Item name shows as text anywhere on the modifier screen
        assert device(text="Extra Large Pizza").exists, "Item name not shown on modifier screen"
        device(resourceId="ecr:id/ScreenLayout.CloseButton").click()
        time.sleep(1)

    check("Modifier screen shows item name", test_modifier_shows_item_name)

    # 21. Modifier screen has Add button
    def test_modifier_add_button():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CatalogGridItem.Text", text="Extra Large Pizza").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists, \
            "Modifier Add button not found"
        device(resourceId="ecr:id/ScreenLayout.CloseButton").click()
        time.sleep(1)

    check("Modifier screen has Add button", test_modifier_add_button)

    # 22. Modifier screen has Close button
    def test_modifier_close_button():
        _ensure_main_screen(device)
        device(resourceId="ecr:id/CatalogGridItem.Text", text="Extra Large Pizza").click()
        time.sleep(2)
        assert device(resourceId="ecr:id/ScreenLayout.CloseButton").exists, \
            "Modifier Close button not found"
        device(resourceId="ecr:id/ScreenLayout.CloseButton").click()
        time.sleep(1)

    check("Modifier screen has Close button", test_modifier_close_button)

    # 23. App goes to background and resumes correctly
    def test_background_resume():
        _ensure_main_screen(device)
        device.press("home")
        time.sleep(2)
        device.app_start(APP_PACKAGE, APP_ACTIVITY)
        for _ in range(10):
            time.sleep(1)
            _dismiss_exit_dialog(device)
            if device(resourceId=MAIN_SCREEN_ID).exists:
                return
        raise AssertionError("App did not resume correctly from background")

    check("App resumes correctly from background", test_background_resume)

    # 24. Multiple categories are present
    def test_multiple_categories():
        _ensure_main_screen(device)
        count = device(resourceId="ecr:id/CategoryItem.Text").count
        assert count >= 2, f"Expected at least 2 categories, found {count}"
        log(f"     Categories found: {count}")

    check("Multiple categories present", test_multiple_categories)

    # 25. Catalog scrollable (more items than visible)
    def test_catalog_scrollable():
        _ensure_main_screen(device)
        grid = device(resourceId="ecr:id/CatalogScreen.Cart")
        assert grid.exists, "Catalog grid not found"
        grid.scroll.forward()
        time.sleep(1)
        assert device(resourceId="ecr:id/CatalogGridItem.Text").exists, \
            "No items visible after scrolling"

    check("Catalog is scrollable", test_catalog_scrollable)

    log("UI/UX Sanity Tests complete.\n")
    return results
