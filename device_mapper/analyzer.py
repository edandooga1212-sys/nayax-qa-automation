# analyzer.py — Reads every element on the current screen, including scrolling to find hidden ones.

import hashlib
import re
import time
import xml.etree.ElementTree as ET

from config import MAX_SCROLLS, SCROLL_PAUSE


# Maps Android class names to friendly type labels
CLASS_TO_TYPE = {
    "Button":        "Button",
    "ImageButton":   "ImageButton",
    "EditText":      "TextField",
    "CheckBox":      "Checkbox",
    "RadioButton":   "RadioButton",
    "Switch":        "Toggle",
    "ToggleButton":  "Toggle",
    "Spinner":       "Dropdown",
    "SeekBar":       "Slider",
    "RatingBar":     "Slider",
    "RecyclerView":  "List",
    "ListView":      "List",
    "TextView":      "Text",
    "ImageView":     "Image",
}


def parse_bounds(bounds_str):
    """
    Converts '[left,top][right,bottom]' into a dictionary with coordinates
    and the center point — which is what we use to click the element.
    """
    nums = re.findall(r"\d+", bounds_str)
    if len(nums) == 4:
        left, top, right, bottom = map(int, nums)
        return {
            "left":     left,
            "top":      top,
            "right":    right,
            "bottom":   bottom,
            "center_x": (left + right) // 2,
            "center_y": (top + bottom) // 2,
            "width":    right - left,
            "height":   bottom - top,
        }
    return None


def get_element_type(class_name, clickable):
    """Return a friendly type label for an element."""
    short = class_name.split(".")[-1]
    for key, label in CLASS_TO_TYPE.items():
        if key in short:
            return label
    return "Clickable" if clickable else "Interactive"


def make_key(element):
    """Create a short unique ID for an element so we can deduplicate across scrolls."""
    raw = "{resource_id}|{text}|{left},{top},{right},{bottom}".format(
        resource_id=element["resource_id"],
        text=element["text"],
        **element["bounds"],
    )
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def parse_hierarchy(xml_string):
    """
    Parse the XML dump of the screen and return a list of all interactive elements.
    Each element is a dictionary with its properties and coordinates.
    """
    elements = []
    try:
        root = ET.fromstring(xml_string)
    except ET.ParseError as e:
        print(f"[Analyzer] Warning: could not parse XML — {e}")
        return elements

    for node in root.iter("node"):
        a = node.attrib

        # Skip elements with no real size
        bounds = parse_bounds(a.get("bounds", ""))
        if not bounds or bounds["width"] == 0 or bounds["height"] == 0:
            continue

        clickable     = a.get("clickable")     == "true"
        scrollable    = a.get("scrollable")    == "true"
        long_clickable = a.get("long-clickable") == "true"
        enabled       = a.get("enabled")       == "true"

        # Only keep elements the user can interact with
        if not (clickable or scrollable or long_clickable):
            continue
        if not enabled:
            continue

        element = {
            "text":         a.get("text", "").strip(),
            "resource_id":  a.get("resource-id", ""),
            "content_desc": a.get("content-desc", "").strip(),
            "class":        a.get("class", ""),
            "package":      a.get("package", ""),
            "bounds":       bounds,
            "type":         get_element_type(a.get("class", ""), clickable),
            "clickable":    clickable,
            "scrollable":   scrollable,
            "long_clickable": long_clickable,
            "checkable":    a.get("checkable") == "true",
            "checked":      a.get("checked")   == "true",
            "focusable":    a.get("focusable") == "true",
        }
        element["key"] = make_key(element)
        elements.append(element)

    return elements


class ScreenAnalyzer:
    def __init__(self, device):
        self.device = device

    def analyze_screen(self, screen_name):
        """
        Capture all interactive elements on the current screen.
        Scrolls down repeatedly to uncover elements that are off-screen,
        then scrolls back to the top when done.
        """
        all_elements = {}   # key → element (deduplicates across scroll positions)

        # First pass — what's visible right now
        for elem in self._dump_and_parse():
            all_elements[elem["key"]] = elem

        # Scroll down to reveal more
        scroll_count    = 0
        prev_count      = len(all_elements)
        no_new_streak   = 0

        info = self.device.info
        w = info.get("displayWidth",  1080)
        h = info.get("displayHeight", 1920)

        while scroll_count < MAX_SCROLLS:
            self.device.swipe(w // 2, int(h * 0.70), w // 2, int(h * 0.30), duration=0.5)
            time.sleep(SCROLL_PAUSE)

            for elem in self._dump_and_parse():
                all_elements[elem["key"]] = elem

            scroll_count += 1
            new_count = len(all_elements)

            if new_count == prev_count:
                no_new_streak += 1
                if no_new_streak >= 2:
                    break           # Two scrolls with nothing new → we've hit the bottom
            else:
                no_new_streak = 0

            prev_count = new_count

        # Scroll back to the top so navigation can continue cleanly
        for _ in range(scroll_count):
            self.device.swipe(w // 2, int(h * 0.30), w // 2, int(h * 0.70), duration=0.3)
            time.sleep(0.3)

        result = list(all_elements.values())
        print(f"[Analyzer] {screen_name}: {len(result)} elements found "
              f"({scroll_count} scroll(s))")
        return result

    def _dump_and_parse(self):
        """Dump the current UI hierarchy and parse it. Returns empty list on failure."""
        try:
            xml = self.device.dump_hierarchy(compressed=False)
            return parse_hierarchy(xml)
        except Exception as e:
            print(f"[Analyzer] Warning: hierarchy dump failed — {e}")
            return []
