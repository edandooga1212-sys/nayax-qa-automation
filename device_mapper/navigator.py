# navigator.py — Handles all physical interactions: clicks, scrolls, swipes, back button.

import time
from config import ACTION_PAUSE, BACK_PAUSE


class Navigator:
    def __init__(self, device):
        self.device = device

    def click_element(self, element):
        """Click the center of an element."""
        x = element["bounds"]["center_x"]
        y = element["bounds"]["center_y"]
        self.device.click(x, y)
        time.sleep(ACTION_PAUSE)

    def press_back(self):
        self.device.press("back")
        time.sleep(BACK_PAUSE)

    def press_home(self):
        self.device.press("home")
        time.sleep(ACTION_PAUSE)

    def scroll_down(self):
        info = self.device.info
        w = info.get("displayWidth",  1080)
        h = info.get("displayHeight", 1920)
        self.device.swipe(w // 2, int(h * 0.70), w // 2, int(h * 0.30), duration=0.5)
        time.sleep(0.8)

    def scroll_up(self):
        info = self.device.info
        w = info.get("displayWidth",  1080)
        h = info.get("displayHeight", 1920)
        self.device.swipe(w // 2, int(h * 0.30), w // 2, int(h * 0.70), duration=0.5)
        time.sleep(0.8)

    def swipe_left(self):
        info = self.device.info
        w = info.get("displayWidth",  1080)
        h = info.get("displayHeight", 1920)
        self.device.swipe(int(w * 0.80), h // 2, int(w * 0.20), h // 2, duration=0.5)
        time.sleep(0.8)

    def swipe_right(self):
        info = self.device.info
        w = info.get("displayWidth",  1080)
        h = info.get("displayHeight", 1920)
        self.device.swipe(int(w * 0.20), h // 2, int(w * 0.80), h // 2, duration=0.5)
        time.sleep(0.8)
