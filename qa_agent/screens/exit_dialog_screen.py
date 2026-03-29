"""
ExitDialogScreen — MainActivity_2
The confirmation dialog shown when the user presses Back from the catalog.
"""
from screens.base_screen import BaseScreen


class ExitDialogScreen(BaseScreen):
    SCREEN_NAME = "MainActivity_2"

    # ── Resource IDs ──────────────────────────────────────────────────────
    CANCEL_BTN  = "ecr:id/NayaxDialog.NegativeBtn"
    CONFIRM_BTN = "ecr:id/NayaxDialog.PositiveBtn"

    # ── Actions ───────────────────────────────────────────────────────────

    def cancel(self) -> None:
        """Dismiss the dialog — stay in the app."""
        self.tap(self.CANCEL_BTN)

    def confirm(self) -> None:
        """Confirm the dialog — exit / proceed."""
        self.tap(self.CONFIRM_BTN)

    # ── Assertions ────────────────────────────────────────────────────────

    def assert_dialog_visible(self) -> None:
        self.assert_visible(self.CONFIRM_BTN, "Exit/confirmation dialog should be visible")

    def assert_dialog_dismissed(self) -> None:
        self.assert_not_visible(self.CONFIRM_BTN, "Dialog should be dismissed")
