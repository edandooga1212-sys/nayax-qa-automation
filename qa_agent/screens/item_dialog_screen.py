"""
ItemDialogScreen — MainActivity_3
The item quantity/details dialog shown when a product is tapped.
"""
from screens.base_screen import BaseScreen


class ItemDialogScreen(BaseScreen):
    SCREEN_NAME = "MainActivity_3"

    # ── Resource IDs ──────────────────────────────────────────────────────
    DIALOG_BOX   = "ecr:id/DialogPhone.Box"
    DIALOG_COL   = "ecr:id/DialogPhone.Column"
    QTY_BOX      = "ecr:id/QuantityDialogPhone.Box"
    QTY_PLUS     = "ecr:id/QuantityDialogPhone.Image"   # + button
    QTY_MINUS    = "ecr:id/QuantityDialogPhone.Image1"  # – button
    QTY_NEXT_BOX = "ecr:id/QuantityDialogPhone.Box1"    # next/confirm inside dialog

    # ── Actions ───────────────────────────────────────────────────────────

    def tap_plus(self, times: int = 1) -> None:
        for _ in range(times):
            self.tap(self.QTY_PLUS)

    def tap_minus(self, times: int = 1) -> None:
        for _ in range(times):
            self.tap(self.QTY_MINUS)

    def tap_next(self) -> None:
        self.tap(self.QTY_NEXT_BOX)

    def set_quantity(self, qty: int) -> None:
        """Tap plus (qty - 1) times assuming quantity starts at 1."""
        if qty > 1:
            self.tap_plus(qty - 1)

    # ── Assertions ────────────────────────────────────────────────────────

    def assert_dialog_open(self) -> None:
        self.assert_visible(self.DIALOG_BOX, "Item dialog should be open")

    def assert_dialog_closed(self) -> None:
        self.assert_not_visible(self.DIALOG_BOX, "Item dialog should be closed")
