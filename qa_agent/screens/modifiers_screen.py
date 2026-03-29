"""
ModifiersScreen — MainActivity_4
The item modifier selection screen shown after tapping + on an item dialog.
"""
from screens.base_screen import BaseScreen


class ModifiersScreen(BaseScreen):
    SCREEN_NAME = "MainActivity_4"

    # ── Resource IDs ──────────────────────────────────────────────────────
    CLOSE_BTN    = "ecr:id/CloseButton.IconButton"
    PLUS_BTN     = "ecr:id/Other.PlusMinusButtonPlus"
    MODIFIER_1   = "ecr:id/Modifiers.DefaultModifierItemImpl_1"
    RADIO_BTN_1  = "ecr:id/Modifiers.DefaultModifierItemImplRadioButton_1"
    MODIFIER_2   = "ecr:id/Modifiers.DefaultModifierItemImpl_2"
    RADIO_BTN_2  = "ecr:id/Modifiers.DefaultModifierItemImplRadioButton_2"
    ADD_ITEM_BTN = "ecr:id/ModifiersScreen.AddItemButton"

    _MODIFIERS  = None  # lazy list
    _RADIO_BTNS = None

    # ── Actions ───────────────────────────────────────────────────────────

    def select_modifier(self, index: int = 0) -> None:
        ids = [self.MODIFIER_1, self.MODIFIER_2]
        self.tap(ids[index % len(ids)])

    def select_radio(self, index: int = 0) -> None:
        ids = [self.RADIO_BTN_1, self.RADIO_BTN_2]
        self.tap(ids[index % len(ids)])

    def tap_add_item(self) -> None:
        self.tap(self.ADD_ITEM_BTN)

    def tap_plus(self) -> None:
        self.tap(self.PLUS_BTN)

    def close(self) -> None:
        self.tap(self.CLOSE_BTN)

    # ── Assertions ────────────────────────────────────────────────────────

    def assert_on_modifiers(self) -> None:
        self.assert_visible(self.ADD_ITEM_BTN, "Modifiers screen should show 'Add Item' button")

    def assert_modifier_selected(self, index: int = 0) -> None:
        ids = [self.RADIO_BTN_1, self.RADIO_BTN_2]
        rid = ids[index % len(ids)]
        el = self.d(resourceId=rid)
        assert el.info.get("checked", False), \
            f"Modifier radio button at index {index} should be selected"

    def assert_add_item_enabled(self) -> None:
        el = self.d(resourceId=self.ADD_ITEM_BTN)
        assert el.info.get("enabled", True), "Add Item button should be enabled"
