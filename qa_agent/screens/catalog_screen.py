"""
CatalogScreen — MainActivity_1
The main product catalog: categories, grid items, search, cart.
"""
from screens.base_screen import BaseScreen


class CatalogScreen(BaseScreen):
    SCREEN_NAME = "MainActivity_1"

    # ── Resource IDs ──────────────────────────────────────────────────────
    MENU_BTN      = "ecr:id/Other.TopBarMenuBtn"
    TOP_BAR_TITLE = "ecr:id/Other.TopBarTitle"
    MAIN_BTN      = "ecr:id/Other.MainButton"
    CART_ICON     = "ecr:id/CatalogScreen.Cart"
    CART_MENU     = "ecr:id/Cart.Menu"
    SEARCH        = "ecr:id/CatalogScreen.Search"
    CATEGORY_ITEM = "ecr:id/CategoryItem.ConstraintLayout"
    GRID_ITEM     = "ecr:id/CatalogGridItem.Box"
    TAB_COLUMN    = "ecr:id/NayaxTabLayout.Column"

    # ── Actions ───────────────────────────────────────────────────────────

    def open_menu(self) -> None:
        self.tap(self.MENU_BTN)

    def open_cart(self) -> None:
        self.tap(self.CART_ICON)

    def tap_search(self) -> None:
        self.tap(self.SEARCH)

    def search_for(self, query: str) -> None:
        self.tap_search()
        self.d(focused=True).set_text(query)

    def tap_category(self, index: int = 0) -> None:
        self.d(resourceId=self.CATEGORY_ITEM)[index].click()

    def tap_product(self, index: int = 0) -> None:
        self.d(resourceId=self.GRID_ITEM)[index].click()

    def tap_tab(self, index: int = 0) -> None:
        self.d(resourceId=self.TAB_COLUMN)[index].click()

    def tap_main_button(self) -> None:
        self.tap(self.MAIN_BTN)

    def get_product_count(self) -> int:
        return self.count(self.GRID_ITEM)

    def get_category_count(self) -> int:
        return self.count(self.CATEGORY_ITEM)

    # ── Assertions ────────────────────────────────────────────────────────

    def assert_on_catalog(self) -> None:
        self.assert_visible(self.GRID_ITEM, "Catalog screen should show the product grid")

    def assert_cart_visible(self) -> None:
        self.assert_visible(self.CART_ICON, "Cart icon should be visible on catalog")

    def assert_products_loaded(self, min_count: int = 1) -> None:
        count = self.get_product_count()
        assert count >= min_count, \
            f"Expected at least {min_count} product(s) in catalog, got {count}"
