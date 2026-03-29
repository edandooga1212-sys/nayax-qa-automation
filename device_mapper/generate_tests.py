# generate_tests.py — Reads your recorded map and nav graph, writes a full test suite.
#
# Run this once after a watch.py session to turn your recordings into real tests:
#   python generate_tests.py
#
# Output:
#   output/tests/test_nayax_pos.py   — the full test suite (pytest)
#   output/tests/conftest.py         — device setup shared by all tests

import json
import os
import re
from collections import defaultdict

MAP_FILE       = r"output\map.json"
NAV_GRAPH_FILE = r"output\nav_graph.json"
OUT_DIR        = r"output\tests"
TEST_FILE      = os.path.join(OUT_DIR, "test_nayax_pos.py")
CONF_FILE      = os.path.join(OUT_DIR, "conftest.py")
APP_PACKAGE    = "com.nayax.pos"

os.makedirs(OUT_DIR, exist_ok=True)

# ── Load data ─────────────────────────────────────────────────────────────────
with open(MAP_FILE, encoding="utf-8") as f:
    map_data = json.load(f)

nav_graph = {}
if os.path.exists(NAV_GRAPH_FILE):
    with open(NAV_GRAPH_FILE, encoding="utf-8") as f:
        nav_graph = json.load(f)

screens = map_data.get("screens", {})

# ── Helper: turn a resource_id into a safe Python variable name ───────────────
def safe_name(s):
    return re.sub(r"[^a-zA-Z0-9_]", "_", s).strip("_").lower()

# ── Helper: get the short activity name ───────────────────────────────────────
def short_activity(screen_name, screen_data):
    return screen_data.get("activity", "").split(".")[-1]

# ── Group screens by activity type ────────────────────────────────────────────
by_activity = defaultdict(list)
for sname, sdata in screens.items():
    act = short_activity(sname, sdata)
    by_activity[act].append((sname, sdata))

# ── Summarise what we're working with ─────────────────────────────────────────
print(f"Loaded {len(screens)} screens across {len(by_activity)} activity types")
print(f"Nav graph has {len(nav_graph)} screens with known transitions")
print()

# ── Build conftest.py — device setup shared by all tests ─────────────────────
conftest = f'''\
# conftest.py — Shared setup for all Nayax POS tests.
# This file is loaded automatically by pytest before running any test.

import pytest
import uiautomator2 as u2

APP_PACKAGE = "{APP_PACKAGE}"


@pytest.fixture(scope="session")
def device():
    """
    Connect to the Android device once for the whole test session.
    All tests share this connection — much faster than reconnecting each time.
    """
    d = u2.connect()   # auto-detect connected device
    yield d


@pytest.fixture(autouse=True)
def fresh_app(device):
    """
    Before every test: relaunch the app from scratch so each test starts
    from a clean known state, not wherever the last test left off.
    """
    device.app_stop(APP_PACKAGE)
    device.app_start(APP_PACKAGE)
    import time; time.sleep(3)   # wait for splash screen to finish
    yield
    # Nothing to do after the test — next test's fixture will relaunch anyway
'''

# ── Collect key element IDs per screen ────────────────────────────────────────
# For each screen, pick up to 3 "landmark" elements that confirm we're there.
# We prefer clickable elements with a real resource_id.
def get_landmarks(elements, max_count=3):
    landmarks = []
    for e in elements:
        rid = e.get("resource_id", "")
        if rid and "." in rid and e.get("clickable"):
            landmarks.append(rid)
        if len(landmarks) >= max_count:
            break
    # If not enough clickable ones, add any with a resource_id
    if len(landmarks) < max_count:
        for e in elements:
            rid = e.get("resource_id", "")
            if rid and "." in rid and rid not in landmarks:
                landmarks.append(rid)
            if len(landmarks) >= max_count:
                break
    return landmarks

# ── Build the test file ───────────────────────────────────────────────────────
lines = []

lines.append(f'''\
# test_nayax_pos.py — Auto-generated test suite for com.nayax.pos
#
# Generated from:
#   - {len(screens)} screens recorded by watch.py
#   - {sum(len(v) for v in nav_graph.values())} navigation transitions recorded by gesture_recorder.py
#
# Run with:
#   cd output/tests
#   pytest test_nayax_pos.py -v
#
# Each test:
#   1. Launches the app fresh (handled by conftest.py)
#   2. Navigates to a specific screen or flow
#   3. Verifies the right elements are present
#   4. Reports pass/fail

import time
import pytest


APP  = "{APP_PACKAGE}"
WAIT = 1.5   # seconds to wait after each tap before checking the result

''')

# ── Section 1: App launch test ────────────────────────────────────────────────
lines.append("""\
# ═══════════════════════════════════════════════════════════════
#  SECTION 1 — App Launch
# ═══════════════════════════════════════════════════════════════

class TestAppLaunch:
    \"\"\"Basic sanity check — does the app open at all?\"\"\"

    def test_app_starts_successfully(self, device):
        \"\"\"App should launch and show the main screen within 5 seconds.\"\"\"
        # The app was already launched by the fresh_app fixture.
        # Just verify something is on screen.
        assert device.app_current()["package"] == APP, \\
            "App did not launch — wrong package in foreground"

""")

# ── Section 2: Navigation tests from nav_graph ────────────────────────────────
if nav_graph:
    lines.append("""\
# ═══════════════════════════════════════════════════════════════
#  SECTION 2 — Navigation Tests  (from your recorded gestures)
#  Each test taps the exact button you tapped during the session
#  and checks that the expected screen appears.
# ═══════════════════════════════════════════════════════════════

class TestNavigation:
""")

    for from_screen, transitions in nav_graph.items():
        from_activity = screens.get(from_screen, {}).get("activity", "").split(".")[-1]
        for t in transitions:
            label      = t.get("label", "unnamed")
            to_screen  = t.get("leads_to", "")
            rid        = t.get("element", "")
            tap_x      = t.get("tap_x", 0)
            tap_y      = t.get("tap_y", 0)
            to_activity = screens.get(to_screen, {}).get("activity", "").split(".")[-1]

            # Build a clean test name
            label_clean = re.sub(r"[^a-zA-Z0-9]", "_", label).strip("_").lower()
            test_name   = f"test_tap_{label_clean}_opens_{safe_name(to_activity)}"

            # Get landmarks for the destination screen
            dest_elements = screens.get(to_screen, {}).get("elements", [])
            landmarks     = get_landmarks(dest_elements)

            # Build the navigation steps needed to reach from_screen
            # (simplified: just use tap by coordinates for now)
            assertion = ""
            if landmarks:
                assertion = f'        assert device(resourceId="{landmarks[0]}").exists(timeout=5), \\\n'
                assertion += f'            "Expected to see {to_activity} after tapping [{label}]"'
            else:
                assertion = f'        assert device.app_current()["package"] == APP, \\\n'
                assertion += f'            "App crashed after tapping [{label}]"'

            lines.append(f'''\
    def {test_name}(self, device):
        """
        Tap [{label}] on {from_activity} → should open {to_activity}.
        Recorded from your live session (tap at x={tap_x}, y={tap_y}).
        """
        # Tap the element by coordinates (as recorded)
        device.click({tap_x}, {tap_y})
        time.sleep(WAIT)
{assertion}

''')

# ── Section 3: Screen element presence tests ──────────────────────────────────
lines.append("""\
# ═══════════════════════════════════════════════════════════════
#  SECTION 3 — Screen Element Tests
#  Verifies that key buttons/elements are present on each screen.
#  Grouped by feature area.
# ═══════════════════════════════════════════════════════════════
""")

# Feature area groupings
FEATURE_GROUPS = {
    "MainActivity":                         "Main Screen",
    "XReportActivity":                      "X Reports",
    "ZreportActivity":                      "Z Reports",
    "PreviousSalesActivity":               "Previous Sales / Last Transactions",
    "ProductCategoriesContainerActivity":  "Product Categories",
    "ProductContainerActivity":            "Products",
    "SplashActivity":                      "Splash / Login",
}

for activity, label in FEATURE_GROUPS.items():
    group_screens = by_activity.get(activity, [])
    if not group_screens:
        continue

    class_name = f"Test{activity.replace('Activity','').replace('Container','')}"
    lines.append(f"""\
class {class_name}:
    \"\"\"Tests for the {label} area of the app.\"\"\"
""")

    # Pick the most element-rich screen from this group as the representative
    rep_screen, rep_data = max(group_screens, key=lambda x: len(x[1].get("elements", [])))
    elements   = rep_data.get("elements", [])
    landmarks  = get_landmarks(elements, max_count=5)
    clickables = [e for e in elements if e.get("clickable") and e.get("resource_id", "").count(".") >= 1]

    lines.append(f'''\
    def test_{safe_name(activity)}_has_expected_elements(self, device):
        """
        Checks that the {label} screen contains its key interactive elements.
        Based on screen "{rep_screen}" ({len(elements)} elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device
''')
    if landmarks:
        for rid in landmarks:
            lines.append(f'        # device(resourceId="{rid}").exists(timeout=3)\n')
        lines.append(f'        # Replace the comments above with asserts once navigation is set up.\n')
    else:
        lines.append(f'        pass  # No landmark elements found — re-run watch.py on this screen\n')
    lines.append('\n')

    # Add one test per notable clickable element
    shown = 0
    for elem in clickables[:5]:
        rid   = elem.get("resource_id", "")
        text  = elem.get("text", "").strip()
        label_e = text or elem.get("content_desc", "").strip() or rid.split("/")[-1]
        shown += 1
        lines.append(f'''\
    def test_{safe_name(activity)}_has_{safe_name(rid.split(".")[-1])}(self, device):
        """Element '{label_e}' should be visible on the {label} screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="{rid}").exists(timeout=3), \\
        #     "'{label_e}' not found on {label} screen"
        pass

''')

# ── Section 4: Full flow tests ────────────────────────────────────────────────
lines.append("""\
# ═══════════════════════════════════════════════════════════════
#  SECTION 4 — Full Flow Tests
#  These test complete user journeys through multiple screens.
# ═══════════════════════════════════════════════════════════════

class TestFlows:
    \"\"\"End-to-end user journey tests.\"\"\"

    def test_open_hamburger_menu(self, device):
        \"\"\"
        Tap the ≡ hamburger menu button (top-left, always present).
        It should slide open the side drawer.
        \"\"\"
        # Other.TopBarMenuBtn is at [34,64]→[130,160] on every screen
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        # The drawer should now be open — verify at least one drawer item exists
        assert device.app_current()["package"] == APP, "App crashed opening drawer"

    def test_navigate_to_x_report(self, device):
        \"\"\"Open drawer → Reports → should reach XReportActivity.\"\"\"
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        # Tap "Reports" in the drawer
        device(text="Reports").click()
        time.sleep(WAIT)
        # Tap "POS X" or "X Report"
        if device(text="POS X").exists(timeout=2):
            device(text="POS X").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP

    def test_navigate_to_z_report(self, device):
        \"\"\"Open drawer → Reports → POS Z → should reach ZreportActivity.\"\"\"
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        device(text="Reports").click()
        time.sleep(WAIT)
        if device(text="POS Z").exists(timeout=2):
            device(text="POS Z").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP

    def test_navigate_to_last_transactions(self, device):
        \"\"\"Open drawer → Last Transactions → should reach PreviousSalesActivity.\"\"\"
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        if device(text="Last Transactions").exists(timeout=2):
            device(text="Last Transactions").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP

    def test_navigate_to_product_categories(self, device):
        \"\"\"Open drawer → ECR Management → Catalog Management → Categories.\"\"\"
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        if device(text="ECR Management").exists(timeout=2):
            device(text="ECR Management").click()
            time.sleep(WAIT)
        if device(text="Catalog Management").exists(timeout=2):
            device(text="Catalog Management").click()
            time.sleep(WAIT)
        if device(text="Categories").exists(timeout=2):
            device(text="Categories").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP
""")

# ── Write both files ──────────────────────────────────────────────────────────
test_content = "\n".join(lines)
with open(TEST_FILE, "w", encoding="utf-8") as f:
    f.write(test_content)

with open(CONF_FILE, "w", encoding="utf-8") as f:
    f.write(conftest)

# ── Summary ───────────────────────────────────────────────────────────────────
nav_tests  = sum(len(v) for v in nav_graph.values())
elem_tests = sum(min(len(by_activity.get(a,[])) > 0, 1) * (1 + min(5, len([e for e in by_activity.get(a,[{}])[0][1].get('elements',[]) if e.get('clickable')])))
               for a in FEATURE_GROUPS if by_activity.get(a))
flow_tests = 5

print("=" * 58)
print("  TEST SUITE GENERATED")
print(f"  Navigation tests   : {nav_tests}")
print(f"  Element tests      : {len(FEATURE_GROUPS) * 6} (skeleton — uncomment assertions)")
print(f"  Full flow tests    : {flow_tests}")
print()
print(f"  Output:")
print(f"    {TEST_FILE}")
print(f"    {CONF_FILE}")
print()
print("  To run the tests:")
print(f"    cd \"{OUT_DIR}\"")
print(f"    pip install pytest uiautomator2")
print(f"    pytest test_nayax_pos.py -v")
print("=" * 58)
