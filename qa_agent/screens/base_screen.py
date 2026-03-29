"""
BaseScreen — every screen class inherits from this.
Wraps uiautomator2 into clean, assertion-ready helpers.
"""
import time
import uiautomator2 as u2


class BaseScreen:
    SCREEN_NAME: str = ""

    def __init__(self, device: u2.Device):
        self.d = device

    # ── Interaction ───────────────────────────────────────────────────────

    def tap(self, resource_id: str, timeout: int = 5) -> None:
        self.d(resourceId=resource_id).click(timeout=timeout)

    def tap_text(self, text: str, timeout: int = 5) -> None:
        self.d(text=text).click(timeout=timeout)

    def tap_desc(self, content_desc: str, timeout: int = 5) -> None:
        self.d(description=content_desc).click(timeout=timeout)

    def long_tap(self, resource_id: str, timeout: int = 5) -> None:
        self.d(resourceId=resource_id).long_click(timeout=timeout)

    def enter_text(self, resource_id: str, text: str) -> None:
        el = self.d(resourceId=resource_id)
        el.click()
        el.set_text(text)

    def press_back(self) -> None:
        self.d.press("back")

    def scroll_down(self, steps: int = 10) -> None:
        self.d.swipe_ext("up", scale=0.6)

    def scroll_up(self, steps: int = 10) -> None:
        self.d.swipe_ext("down", scale=0.6)

    # ── Waiting ───────────────────────────────────────────────────────────

    def wait_for(self, resource_id: str, timeout: int = 10) -> bool:
        return self.d(resourceId=resource_id).wait(timeout=timeout)

    def wait_for_text(self, text: str, timeout: int = 10) -> bool:
        return self.d(text=text).wait(timeout=timeout)

    def wait_gone(self, resource_id: str, timeout: int = 10) -> bool:
        return self.d(resourceId=resource_id).wait_gone(timeout=timeout)

    # ── Querying ──────────────────────────────────────────────────────────

    def is_visible(self, resource_id: str) -> bool:
        return self.d(resourceId=resource_id).exists(timeout=2)

    def is_text_visible(self, text: str) -> bool:
        return self.d(text=text).exists(timeout=2)

    def get_text(self, resource_id: str) -> str:
        return self.d(resourceId=resource_id).get_text(timeout=5)

    def count(self, resource_id: str) -> int:
        return len(self.d(resourceId=resource_id))

    # ── Assertions ────────────────────────────────────────────────────────

    def assert_visible(self, resource_id: str, msg: str = "") -> None:
        assert self.is_visible(resource_id), \
            msg or f"[{self.SCREEN_NAME}] Expected visible: {resource_id}"

    def assert_not_visible(self, resource_id: str, msg: str = "") -> None:
        assert not self.is_visible(resource_id), \
            msg or f"[{self.SCREEN_NAME}] Expected NOT visible: {resource_id}"

    def assert_text_visible(self, text: str, msg: str = "") -> None:
        assert self.is_text_visible(text), \
            msg or f"[{self.SCREEN_NAME}] Expected text on screen: '{text}'"

    def assert_element_text(self, resource_id: str, expected: str) -> None:
        actual = self.get_text(resource_id)
        assert actual == expected, \
            f"[{self.SCREEN_NAME}] {resource_id}: expected '{expected}', got '{actual}'"

    def assert_count(self, resource_id: str, expected_count: int) -> None:
        actual = self.count(resource_id)
        assert actual == expected_count, \
            f"[{self.SCREEN_NAME}] {resource_id}: expected {expected_count} element(s), got {actual}"

    # ── Utilities ─────────────────────────────────────────────────────────

    def screenshot(self, path: str) -> None:
        self.d.screenshot(path)

    def current_activity(self) -> str:
        return self.d.app_current().get("activity", "")
