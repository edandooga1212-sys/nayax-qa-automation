"""
test_generator.py — Agent 2: The Writer
=========================================
The Test Generator reads the app map (from FlowExplorerAgent) and the Nova 55F
flow documentation, then asks Claude to write complete, working Python test code
for each flow. The generated tests are saved directly into your tests/ folder.

WHY THIS AGENT EXISTS:
-----------------------
Writing test code manually is slow. If the app has 17 flows and each test
takes 30 minutes to write, that's 8+ hours of work. This agent does it
in minutes by describing the flow to Claude and saying "write a Python
test for this that fits into our existing test framework."

WHAT CLAUDE DOES HERE:
-----------------------
Claude receives:
  1. The full app map (from FlowExplorer) — exact element IDs and navigation
  2. A flow description — what the flow does step by step
  3. Your existing test code as a reference — so Claude matches your style
  4. A prompt: "write a complete Python test function for this flow"

Claude returns:
  Complete Python test code that fits into your existing run_tests_cli.py
  framework (same run(device, log) pattern, same check() helper).

HOW TO USE:
-----------
  from agents import TestGeneratorAgent
  agent = TestGeneratorAgent()

  # Generate tests for all flows from the tutorial
  agent.generate_all()

  # Generate a test for one specific flow
  code = agent.generate_for_flow(
      flow_name="Process a Refund",
      flow_steps=["Tap three-dots", "Tap Refund Item", "Select item", "Approve"]
  )
"""

import time
import json
import difflib
from pathlib import Path
from .base_agent import BaseAgent, MODEL_FAST, OUTPUT_DIR, BASE_DIR


# ─────────────────────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────────────────────

GENERATOR_SYSTEM = """
You are a senior QA automation engineer with 10+ years of experience writing
professional test suites for Android POS systems. You write tests the way a
real QA team would — structured, step-by-step, with assertions at every
meaningful point, not just at the end.

Your tests serve two purposes:
  1. They VERIFY the app works correctly.
  2. They DOCUMENT exactly how the app is supposed to behave, step by step.
     A new team member reading your tests should understand the full flow
     without needing any other documentation.

══════════════════════════════════════════════════════════
FRAMEWORK RULES  (you must follow these exactly)
══════════════════════════════════════════════════════════
1. Every test file has a run(device, log) function that returns a list of result tuples.
2. Tests use a check(name, fn) helper that catches exceptions and records PASS/FAIL.
3. Use uiautomator2 for all device interactions (device is the u2 connection object).
4. Use time.sleep() for waits — 1-2 seconds after taps, 2-3 seconds after navigation.
5. Wrap each logical test as a nested def inside run().
6. Resource IDs use the format: ecr:id/Element.Name or com.nayax.pos:id/element_name.
7. Always call go_to_main(device) at the start of each test for a clean starting state.
8. Always call dismiss(device) after navigation to clear any blocking dialogs.

══════════════════════════════════════════════════════════
HELPER FUNCTIONS  (import from shared — never redefine)
══════════════════════════════════════════════════════════
- go_to_main(device)                   → restart app and reach main catalog screen
- dismiss(device)                      → dismiss any blocking dialog
- add_item(device)                     → add one item to cart (handles modifiers automatically)
- open_payment(device)                 → add item + open the payment screen
- close_payment(device)                → close the payment screen and return to catalog
- find_in_drawer(device, text)         → open drawer, scroll until item found, click it
- catalog_hamburger(device)            → switch to Catalog tab and open hamburger
- tables_hamburger(device)             → switch to Tables tab and open hamburger
- three_dots(device)                   → open the three-dots cart context menu
- clear_cart(device)                   → clear all items from cart via context menu

IMPORT LINE (put at top of every generated file):
  from tests.generated._shared import (
      go_to_main, dismiss, add_item, open_payment, close_payment,
      find_in_drawer, catalog_hamburger, tables_hamburger, three_dots, clear_cart,
      MAIN_SCREEN, HAMBURGER, TOTAL_BTN, PAYMENT_LIST, CART_MENU
  )

══════════════════════════════════════════════════════════
VERIFIED RESOURCE IDs  (confirmed live on device af8e6020)
══════════════════════════════════════════════════════════
- Main catalog screen: ecr:id/CatalogScreen.Cart   ← USE THIS for "am I on catalog?"
- Catalog grid       : ecr:id/Phone.ItemsGrid
- Hamburger button   : ecr:id/Other.TopBarMenuBtn
- Category items     : ecr:id/CategoryItem.Text
- Catalog items      : ecr:id/CatalogGridItem.Text
- Charge/Total button: ecr:id/Other.MainButton
- Cart menu button   : ecr:id/Cart.Menu
- Open Day button    : com.nayax.pos:id/btn_open_cashier
- Start Shift button : com.nayax.pos:id/btn_start_shift
- Modifier add button: ecr:id/ModifiersScreen.AddItemButton
- Modifier item 1    : ecr:id/Modifiers.DefaultModifierItemImpl_1
- Payment list       : ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList
- Transaction row    : ecr:id/PhoneScreen.PhoneScreenTransactionListItem

══════════════════════════════════════════════════════════
REAL DEVICE DATA — The Chum Bucket (device af8e6020)
══════════════════════════════════════════════════════════
App package : com.nayax.pos
App version : 2.221.74.0 (build 4944)
Screen size : 720×1280 px

CATALOG CATEGORIES (tap ecr:id/CategoryItem.Text):
  Pizza | Pasta | Salad | Top Up | Drinks

CATALOG PRODUCTS (visible without category filter):
  Extra Large Pizza  $25.00
  Item with variable price  $46.55
  Large Pizza  $20.00  ← has modifier screen (choose sauce)
  Medium Pizza  $15.00
  פריט בדיקה  $10.00
  פריט ללא מע"מ  $100.00

MODIFIER SCREEN (appears after tapping Large Pizza):
  Title: "Large Pizza"
  Section: "Sauce  Choose one"
  Options: Pesto | Alfredo | Tomato Sauce
  Confirmation button: ecr:id/ModifiersScreen.AddItemButton

HAMBURGER DRAWER MENU (EXACT TEXT — case-sensitive!):
  The drawer is a SINGLE scrollable list. ALL items below are in the
  CATALOG tab hamburger. The top section is visible without scrolling.
  The bottom section requires scrolling DOWN.

  TOP SECTION (visible immediately):
    "Reports"           → expands to show POS X, POS Z, POS Reports, Advanced Reports
    "Last transactions" ← lowercase t  (NOT "Last Transactions")
    "Incoming payment"  ← lowercase p
    "Gift card balance" ← lowercase c, b (NOT "Gift Card Balance")
    "Prepaid card balance"

  BOTTOM SECTION (requires 3-4 small swipes DOWN to reveal):
    "Attendance clock"  ← lowercase c  (NOT "Attendance Clock")
    "ECR management"    ← lowercase m  (NOT "ECR Management")
                          → tapping this navigates to the catalog/ECR screen
    "Close Trading Day"
    "Log Out"
    "Support"

  HOW TO SCROLL THE DRAWER:
    Use: device.swipe(360, 550, 360, 350, duration=0.4) — repeat 3-5 times
    Use find_in_drawer(device, "text") from _shared.py — handles scrolling automatically

  CRITICAL: DO NOT use Title Case for menu items. Always use exact lowercase
  text as shown above or the test will fail with element-not-found errors.

══════════════════════════════════════════════════════════
HOW TO WRITE EACH TEST  (professional QA standard)
══════════════════════════════════════════════════════════

Every test function must follow this exact structure:

  def test_[descriptive_name]():
      \"\"\"
      TC-[MODULE]-[NUMBER] | [Priority] | [Category]
      ─────────────────────────────────────────────────
      WHAT THIS TEST VERIFIES:
        One or two sentences explaining exactly what behaviour is being confirmed
        and why it matters from a business/user perspective.

      PRECONDITIONS:
        - List every condition that must be true before this test runs
        - e.g. "Trading day is open", "At least one product exists in catalog"

      STEPS & EXPECTED RESULTS:
        Step 1: [action taken]
                Expected: [what should happen]
        Step 2: [action taken]
                Expected: [what should happen]
        ... (one line per step)

      WHAT A FAILURE HERE MEANS:
        Plain-English explanation of what is broken if this test fails.
        e.g. "Customer cannot complete a purchase — revenue impact."
      \"\"\"

      # ── PRECONDITION: start from a known clean state ──────────────
      log("  PRECONDITION → Launching app and reaching main catalog screen")
      go_to_main(device)
      dismiss(device)

      # ── STEP 1: [description of step] ────────────────────────────
      log("  STEP 1 → [what you are doing]")
      [action code here]
      time.sleep(1.5)
      assert [condition], "FAIL at Step 1: [plain English explanation of what is missing or wrong]"
      log("  STEP 1 PASS → [what was confirmed]")

      # ── STEP 2: [description of step] ────────────────────────────
      log("  STEP 2 → [what you are doing]")
      [action code here]
      time.sleep(1.5)
      assert [condition], "FAIL at Step 2: [plain English explanation]"
      log("  STEP 2 PASS → [what was confirmed]")

      # ... continue for every meaningful step in the flow ...

      log("  ALL STEPS PASS → [one-line summary of what was fully verified]")


══════════════════════════════════════════════════════════
TEST NAMING RULES
══════════════════════════════════════════════════════════
- Test IDs: TC-[MODULE]-[NUMBER]  e.g. TC-PUR-001, TC-RPT-003, TC-ATT-002
  Modules: PUR=Purchase, RFD=Refund, RPT=Report, ATT=Attendance,
           TRD=Trading Day, CAT=Catalog, CST=Customer, PAY=Payment

- Priority levels:
    P1 - CRITICAL : App cannot function without this working
    P2 - HIGH     : Major feature broken, significant user impact
    P3 - MEDIUM   : Feature degraded but workaround exists
    P4 - LOW      : Minor issue, cosmetic or edge case

- Categories:
    Smoke      : Fast basic check — "is it even working?"
    Functional : Tests a complete user-facing feature
    Regression : Guards against a previously known bug coming back
    Edge Case  : Tests unusual or boundary inputs

══════════════════════════════════════════════════════════
ASSERTION RULES  (critical — follow exactly)
══════════════════════════════════════════════════════════
- Assert after EVERY meaningful step, not just the last one.
- Every assertion message must be in plain English and say:
    * WHICH step failed (e.g. "FAIL at Step 3")
    * WHAT was missing or wrong (e.g. "Payment list not visible")
    * WHY it matters (e.g. "— customer cannot select a payment method")
- Example of a GOOD assertion message:
    assert device(resourceId="ecr:id/Other.MainButton").exists(timeout=3), \
        "FAIL at Step 2: Total/Charge button not visible after adding item to cart — " \
        "customer cannot proceed to payment"
- Example of a BAD assertion message (never write these):
    assert x.exists, "element not found"

══════════════════════════════════════════════════════════
LOG OUTPUT RULES
══════════════════════════════════════════════════════════
The log() calls are how a QA engineer reads what happened during the run.
They must read like a professional test report, not debug output.

Good log output looks like:
  PRECONDITION → App launched, main catalog screen visible
  STEP 1 → Opening hamburger menu via ecr:id/Other.TopBarMenuBtn
  STEP 1 PASS → Hamburger menu opened, 8 menu items visible
  STEP 2 → Tapping 'Reports' in the side menu
  STEP 2 PASS → Reports sub-menu opened
  STEP 3 → Tapping 'POS X' from reports list
  STEP 3 PASS → X Report screen loaded (XReportActivity confirmed)
  ALL STEPS PASS → Full X Report navigation flow verified end-to-end

══════════════════════════════════════════════════════════
COVERAGE REQUIREMENTS
══════════════════════════════════════════════════════════
For each flow, write tests that cover ALL of these:
  1. Happy path    — the normal successful flow, every step verified
  2. UI presence   — all key buttons/elements exist before interaction
  3. Navigation    — each screen transition is verified (not just assumed)
  4. State change  — verify state BEFORE and AFTER each action
  5. Edge case     — at least one test for a boundary condition or error state
  6. Recovery      — verify the user can get back to a clean state after the flow

Minimum 6 tests per flow. Aim for 8-10 for P1 flows.

══════════════════════════════════════════════════════════
HUMAN-LIKE FLOW RULES  ★ HIGHEST PRIORITY — read carefully
══════════════════════════════════════════════════════════
Every test must feel like a real human (a cashier) using the app — NOT like
a robot hammering buttons. This is the single most important quality rule.

PACING — behave like a person:
  - Use time.sleep(1.0) to time.sleep(2.0) between most taps.
  - Use time.sleep(2.5) to time.sleep(3.5) after navigation (screen loads need breathing room).
  - NEVER use time.sleep(0) or sleep less than 0.8s between actions.
  - Vary the sleep durations slightly — a human does not tap at exactly 1.000s intervals.
    Example: sleep(1.2), sleep(1.8), sleep(1.5) — not sleep(1), sleep(1), sleep(1).

THINK FROM THE USER'S PERSPECTIVE:
  - Ask: "What would a cashier actually DO here?" — then write that.
  - A cashier taps an item, glances at the cart, taps checkout, waits for the screen.
  - They do NOT instantly assert 12 things in 0.1 seconds.
  - Every action should reflect a real intention, not a mechanical check.

RECOVERY STEPS — handle the unexpected like a human would:
  - After every navigation, check for blocking dialogs and dismiss them.
  - If a screen doesn't load in time, log it clearly and skip — don't crash.
  - Write a helper or inline check: if unexpected popup appears → dismiss → continue.
  - Example pattern:
      if device(text="OK").exists: device(text="OK").click(); time.sleep(0.8)
      if device(text="Close").exists: device(text="Close").click(); time.sleep(0.8)

NATURAL STEP FLOW — mirror how a real session goes:
  - Start fresh every test (go_to_main + dismiss).
  - Do one thing at a time — tap, wait, verify, move on.
  - If a step has two parts (tap + confirm), treat them as two separate logged steps.
  - End every test by returning to a clean state so the next test isn't affected.

LOG MESSAGES — write them like a person narrating what they're doing:
  - BAD:  "STEP 1 → click element"
  - GOOD: "STEP 1 → Cashier taps 'Medium Pizza' from the catalog grid"
  - BAD:  "STEP 2 → assert payment list"
  - GOOD: "STEP 2 → Cashier arrives at payment screen — checking all payment options visible"

TIMING REFERENCE TABLE (use these as your baseline):
  After tapping a menu item:        sleep(1.5)
  After opening a new screen:       sleep(2.5)
  After tapping a button:           sleep(1.2)
  After entering text/PIN:          sleep(1.0)
  After completing a transaction:   sleep(3.0)
  Between scrolls:                  sleep(0.7)

══════════════════════════════════════════════════════════
RESPONSE FORMAT
══════════════════════════════════════════════════════════
- Return ONLY Python code — no markdown fences, no explanation before or after.
- Start with the module docstring, then imports, then run().
- The file must be complete and ready to save and run immediately.
"""


# ─────────────────────────────────────────────────────────────
# KNOWN FLOWS — from the Nayax Nova 55F tutorial pages
# ─────────────────────────────────────────────────────────────
# Each flow has a name (for the file/function name), a description
# (the overall goal), and a list of steps (the actual UI sequence).
# Claude uses these steps to know WHAT to test.

NOVA_55F_FLOWS = [
    {
        "id": "trading_day",
        "name": "Open and Close Trading Day",
        "description": "Opening and closing the trading day from the Tables tab hamburger menu",
        "steps": [
            "Switch to Tables tab (second tab in bottom navigation)",
            "Tap hamburger menu button (ecr:id/Other.TopBarMenuBtn)",
            "Scroll up in the menu — Trading Day items are at the top",
            "Verify 'OPEN DAY' or 'END DAY' button is visible",
            "The OPEN DAY button has resource-id: com.nayax.pos:id/btn_open_cashier",
            "If OPEN DAY visible: tap it → Open Shift screen appears",
            "On Open Shift screen: tap 'START SHIFT' button",
            "If print error dialog appears: dismiss it with 'Close'",
            "Verify app reaches main catalog screen after opening day",
        ],
        "critical_notes": [
            "There are TWO hamburger menus — one per tab. Trading Day is ONLY in Tables tab menu.",
            "The Tables tab menu opens scrolled to the middle — scroll UP to see Trading Day items",
            "Button text is 'OPEN DAY' not 'Open Trading Day' — documentation is wrong",
            "After OPEN DAY a START SHIFT dialog appears — must tap START SHIFT to complete",
            "A print error may appear after START SHIFT — dismiss it with 'Close'",
        ]
    },
    {
        "id": "process_purchase",
        "name": "Process a Purchase",
        "description": "Full purchase flow: select items, view total, choose payment method",
        "steps": [
            "Select a category from the category bar to filter items",
            "Tap an item in the catalog grid to open modifier screen",
            "On modifier screen: select a modifier option, then tap 'Add' button",
            "Verify item appears in cart and charge button (ecr:id/Other.MainButton) is visible",
            "Tap the yellow 'Total' / 'Charge' button",
            "Verify payment screen opens with payment method list",
            "Verify Cash, Credit Card, Quick Cash, Gift Card options all visible",
            "Tap Cash payment method",
            "Verify cash input screen opens",
            "Verify 'Approve' button is present",
        ],
        "critical_notes": [
            "The charge button ID is ecr:id/Other.MainButton",
            "Payment methods list ID: ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList",
            "Modifier screen add button: ecr:id/ModifiersScreen.AddItemButton",
        ]
    },
    {
        "id": "refund",
        "name": "Process a Refund",
        "description": "Refund flow using the three-dots context menu",
        "steps": [
            "Add an item to cart",
            "Tap the cart menu button (three-dots on right side)",
            "Select 'Refund Item' from the context menu",
            "Verify refund list appears with items shown as negative values",
            "Select the item to refund",
            "Choose payment method to process refund",
            "Verify confirmation screen appears",
            "To exit refund mode: tap three-dots again → 'Product Charge'",
        ],
        "critical_notes": [
            "Refund items show negative values (with minus sign) in the list",
            "Cart menu button ID: ecr:id/Cart.Menu",
            "To exit refund mode use 'Product Charge' from three-dots menu",
        ]
    },
    {
        "id": "attendance_clock",
        "name": "Clock In and Clock Out",
        "description": "Attendance clock from the Catalog tab hamburger menu",
        "steps": [
            "Ensure on Catalog tab (first tab)",
            "Tap hamburger menu (ecr:id/Other.TopBarMenuBtn)",
            "Scroll DOWN in the drawer — 'Attendance clock' is below the fold",
            "Tap 'Attendance clock' from menu (EXACT TEXT: lowercase c)",
            "Attendance screen opens with employee password field",
            "Verify 'Clock In' and 'Clock Out' buttons are present",
            "Verify local time is displayed",
        ],
        "critical_notes": [
            "EXACT MENU TEXT: 'Attendance clock' (lowercase c) — NOT 'Attendance Clock'",
            "This item requires scrolling DOWN in the drawer to find it",
            "Use find_in_drawer(device, 'Attendance clock') from _shared.py",
            "Attendance Clock is in CATALOG tab hamburger menu, not Tables tab",
            "Must clock out or time clock keeps running — important warning to verify",
        ]
    },
    {
        "id": "assign_customer",
        "name": "Assign Transaction to Customer",
        "description": "Attach a customer profile to a transaction via three-dots menu",
        "steps": [
            "Add item to cart",
            "Tap three-dots context menu",
            "Select 'Add Customer' from menu",
            "Verify customer list opens",
            "Tap a customer from the list to assign",
            "Verify transaction is linked to customer",
        ],
        "critical_notes": [
            "Three-dots menu option text: 'Add Customer'",
            "Customer must exist in the system before this flow works",
        ]
    },
    {
        "id": "sms_notifications",
        "name": "SMS Ready Order Notifications",
        "description": "Send SMS to customer when order is ready using two separate menu actions",
        "steps": [
            "Add item to cart",
            "Tap three-dots menu → 'Add customer details for SMS'",
            "Enter customer phone number and name, tap Save",
            "Tap 'Click to Pay' / charge button",
            "Complete payment with Approve",
            "After payment: tap hamburger menu → 'Order is Ready by SMS'",
            "Enter the receipt number",
            "Tap Send to notify customer",
        ],
        "critical_notes": [
            "Two steps required: first attach SMS details BEFORE payment, then send AFTER",
            "'Order is Ready by SMS' is in hamburger menu (Catalog tab), not three-dots",
        ]
    },
    {
        "id": "x_report",
        "name": "Generate X Report",
        "description": "Generate a POS X report from the hamburger menu",
        "steps": [
            "Tap hamburger menu on Catalog tab",
            "Tap 'Reports'",
            "Tap 'POS X'",
            "Verify X report loads on screen",
            "Tap three-circles icon to see delivery options",
            "Verify Print and Email options are available",
        ],
        "critical_notes": [
            "Navigation: Hamburger > Reports > POS X",
            "Export options opened with three-circles icon (not three-dots)",
        ]
    },
    {
        "id": "z_report",
        "name": "Generate Z Report",
        "description": "Generate a POS Z report with date range from the hamburger menu",
        "steps": [
            "Tap hamburger menu on Catalog tab",
            "Tap 'Reports'",
            "Tap 'POS Z'",
            "Tap three-line filter icon to set date range",
            "Use calendar to select date range, tap Approve",
            "Tap three-dots icon for delivery options",
            "Verify Print and Email options available",
        ],
        "critical_notes": [
            "Navigation: Hamburger > Reports > POS Z",
            "Z Report requires date range selection unlike X Report",
        ]
    },
    {
        "id": "periodic_report",
        "name": "Generate Periodic Report",
        "description": "Generate a periodic report from Advanced Reports section",
        "steps": [
            "Tap hamburger menu",
            "Tap 'Reports'",
            "Tap 'Advanced Reports'",
            "Tap 'Periodic Reports'",
            "Select date range using calendar",
            "Tap approve/confirm button",
            "Verify report loads",
            "Tap printer icon for print/email options",
        ],
        "critical_notes": [
            "Navigation: Hamburger > Reports > Advanced Reports > Periodic Reports",
        ]
    },
    {
        "id": "product_report",
        "name": "Generate Product Report",
        "description": "Generate a product report with filters from Advanced Reports",
        "steps": [
            "Tap hamburger menu",
            "Tap 'Reports'",
            "Tap 'Advanced Reports'",
            "Tap 'Product Reports'",
            "Verify report loads",
            "Tap three-line filter on right side to filter by product/category",
            "Select filter options, tap checkmark",
            "Verify filtered report appears",
            "Tap envelope icon to email report",
        ],
        "critical_notes": [
            "Navigation: Hamburger > Reports > Advanced Reports > Product Reports",
            "Filter button is on the RIGHT side of the screen (not the hamburger on left)",
        ]
    },
]


# ─────────────────────────────────────────────────────────────
# FLOW FILES — hand-written test files that are also tracked
# for learning (in addition to the auto-generated ones)
# ─────────────────────────────────────────────────────────────
FLOW_FILES = [
    {"id": "nova_flows",         "path": BASE_DIR / "tests" / "nova_flows.py"},
    {"id": "transaction_tests",  "path": BASE_DIR / "tests" / "transaction_tests.py"},
    {"id": "regression_tests",   "path": BASE_DIR / "tests" / "regression_tests.py"},
    {"id": "ui_sanity",          "path": BASE_DIR / "tests" / "ui_sanity.py"},
    {"id": "hardware_sanity",    "path": BASE_DIR / "tests" / "hardware_sanity.py"},
]


class TestGeneratorAgent(BaseAgent):
    """
    Agent 2: Generates Python test code for each Nova 55F flow.

    Reads the app map from FlowExplorerAgent and generates test files
    that match the existing run(device, log) / check() framework.
    """

    def __init__(self, device_serial: str = "af8e6020"):
        super().__init__("TestGenerator", device_serial)
        # Where generated tests get saved
        self.generated_dir = BASE_DIR / "tests" / "generated"
        self.generated_dir.mkdir(exist_ok=True)
        # Where original snapshots are saved (for learning from your edits)
        self.snapshots_dir = OUTPUT_DIR / "snapshots"
        self.snapshots_dir.mkdir(exist_ok=True)
        # Where learned patterns are stored
        self.learned_patterns_file = OUTPUT_DIR / "learned_patterns.json"

    # ─────────────────────────────────────────────────────────────
    # MAIN ENTRY POINTS
    # ─────────────────────────────────────────────────────────────

    def generate_all(self) -> list:
        """
        Generate test files for ALL 17 Nova 55F flows.

        Returns:
            List of paths to generated test files.
        """
        self.section("Loading app map from FlowExplorer")
        app_map = self._load_app_map()

        self.section("Loading existing test code as style reference")
        reference_code = self._load_reference_code()

        self.section("Loading Nova 55F system knowledge")
        knowledge = self._load_knowledge()

        # ── Summarize & confirm knowledge before generating ───────────────
        # Ask Claude to explain in plain English what it learned, so you can
        # catch any misunderstandings before 10+ test files are generated.
        knowledge = self._confirm_knowledge(knowledge)

        generated_files = []
        total = len(NOVA_55F_FLOWS)

        for i, flow in enumerate(NOVA_55F_FLOWS, 1):
            self.section(f"Generating test {i}/{total}: {flow['name']}")
            try:
                path = self.generate_for_flow(
                    flow_name=flow["name"],
                    flow_id=flow["id"],
                    flow_steps=flow["steps"],
                    flow_description=flow["description"],
                    critical_notes=flow.get("critical_notes", []),
                    app_map=app_map,
                    reference_code=reference_code,
                    knowledge=knowledge,
                )
                generated_files.append(path)
                self.log.info(f"  ✓ Generated: {path.name}")
            except Exception as e:
                self.log.error(f"  ✗ Failed to generate '{flow['name']}': {e}")

        self.section("Generation Complete")
        self.log.info(f"  Generated {len(generated_files)}/{total} test files")
        self.log.info(f"  Saved in: tests/generated/")

        # Create an __init__.py so the generated tests are importable
        self._create_generated_init(generated_files)

        self.cost_summary()
        return generated_files

    def generate_for_flow(
        self,
        flow_name: str,
        flow_id: str,
        flow_steps: list,
        flow_description: str = "",
        critical_notes: list = None,
        app_map: dict = None,
        reference_code: str = "",
        knowledge: str = "",
    ) -> Path:
        """
        Generate a Python test file for one specific flow.

        Args:
            flow_name:        Human-readable name (e.g. "Process a Refund")
            flow_id:          File-safe ID (e.g. "refund")
            flow_steps:       List of step strings describing the flow
            flow_description: One-sentence description of the flow
            critical_notes:   List of gotchas / tricky things about this flow
            app_map:          The app map from FlowExplorer (optional but better)
            reference_code:   Sample test code to use as style reference
            knowledge:        Nova 55F system knowledge for context

        Returns:
            Path to the generated .py file.
        """
        if app_map is None:
            app_map = self._load_app_map()
        if not reference_code:
            reference_code = self._load_reference_code()
        if not knowledge:
            knowledge = self._load_knowledge()

        # Load patterns learned from your previous manual edits
        # Includes flow-specific patterns + global patterns from hand-written files
        all_learned = self._load_learned_patterns()
        learned_patterns = list(all_learned.get(flow_id, []))
        for entry in FLOW_FILES:
            learned_patterns += all_learned.get(entry["id"], [])
        learned_patterns = list(dict.fromkeys(learned_patterns))  # deduplicate, preserve order
        if learned_patterns:
            self.log.info(f"  Applying {len(learned_patterns)} learned pattern(s) for '{flow_id}'")

        # Extract relevant parts of the app map for this flow
        # (reduces token cost by only including relevant screens)
        relevant_map = self._extract_relevant_map(flow_id, app_map)

        # Build the prompt for Claude
        prompt = self._build_generation_prompt(
            flow_name=flow_name,
            flow_description=flow_description,
            flow_steps=flow_steps,
            critical_notes=critical_notes or [],
            relevant_map=relevant_map,
            reference_code=reference_code,
            knowledge=knowledge,
            learned_patterns=learned_patterns,
        )

        # Ask Claude to write the test code
        # We use streaming because test files can be 200+ lines
        self.log.info(f"  Asking Claude to write tests for: {flow_name}")
        generated_code = self.ask(
            prompt=prompt,
            system=GENERATOR_SYSTEM,
            model=MODEL_FAST,   # Sonnet is great at code generation
            stream=True,        # Stream because output is long
            use_thinking=False, # No need for thinking here — direct task
            max_tokens=8192,
        )

        # Clean up the code (remove markdown fences if present)
        code = self._clean_code(generated_code)

        # Save to tests/generated/<flow_id>_tests.py
        filename = f"test_{flow_id}.py"
        path = self.generated_dir / filename

        with open(path, "w", encoding="utf-8") as f:
            f.write(code)

        self.log.info(f"  Saved → tests/generated/{filename}")

        # Save a snapshot of what was generated — used later to detect your manual edits
        self._save_snapshot(flow_id, code)

        return path

    def generate_from_description(self, description: str) -> Path:
        """
        Generate a test file from a plain English description.
        This lets you describe a flow in your own words and Claude writes the test.

        Example:
            agent.generate_from_description(
                "Test that when I add 3 items to cart and tap checkout, "
                "the total shown on the payment screen equals the sum of all 3 items"
            )

        Args:
            description: Plain English description of what to test

        Returns:
            Path to the generated .py file.
        """
        # Ask Claude to first extract flow steps from the description
        extraction_prompt = f"""
The user wants to test this scenario on the Nayax POS:
"{description}"

Please respond with a JSON object containing:
{{
  "flow_name": "short descriptive name",
  "flow_id": "snake_case_file_id",
  "flow_description": "one sentence description",
  "flow_steps": ["step 1", "step 2", ...],
  "critical_notes": ["any important notes"]
}}

Be specific with UI steps — mention exact button names and resource IDs where possible.
"""
        raw = self.ask(extraction_prompt, model=MODEL_FAST, max_tokens=1024)

        # Parse the extraction
        import json
        try:
            # Strip markdown fences
            text = raw.strip()
            if text.startswith("```"):
                lines = text.splitlines()
                text = "\n".join(lines[1:-1])
            flow_data = json.loads(text)
        except Exception as e:
            self.log.error(f"  Failed to parse flow extraction: {e}")
            flow_data = {
                "flow_name":        "Custom Flow",
                "flow_id":          "custom_flow",
                "flow_description": description[:100],
                "flow_steps":       [description],
                "critical_notes":   [],
            }

        return self.generate_for_flow(**flow_data)

    # ─────────────────────────────────────────────────────────────
    # HELPERS
    # ─────────────────────────────────────────────────────────────

    def _confirm_knowledge(self, knowledge: str) -> str:
        """
        Ask Claude to summarize what it learned from the knowledge base,
        so any misunderstandings are caught before generating 10+ files.
        Returns the original knowledge string (we log the summary but don't replace it).
        """
        self.log.info("  Confirming knowledge base with Claude...")
        prompt = (
            "You are about to generate automated test files for the Nayax POS app.\n"
            "Here is the knowledge base you will use:\n\n"
            f"{knowledge[:3000]}\n\n"
            "In 3-5 bullet points, summarize the most critical facts you will rely on "
            "(exact menu text, resource IDs, navigation order). "
            "Flag anything that seems ambiguous or contradictory."
        )
        try:
            summary = self.ask(prompt=prompt, model=MODEL_FAST, max_tokens=512)
            self.log.info("  Knowledge confirmation:\n" + summary)
        except Exception as e:
            self.log.warning(f"  Knowledge confirmation skipped: {e}")
        return knowledge

    def _build_generation_prompt(
        self,
        flow_name, flow_description, flow_steps,
        critical_notes, relevant_map, reference_code,
        knowledge: str = "",
        learned_patterns: list = None,
    ) -> str:
        """Build the complete prompt sent to Claude for test generation."""

        steps_text = "\n".join(f"  {i+1}. {step}" for i, step in enumerate(flow_steps))
        notes_text = "\n".join(f"  ⚠️  {note}" for note in critical_notes) if critical_notes else "  None"

        # Format relevant map (only show first 3000 chars to control cost)
        import json
        map_text = json.dumps(relevant_map, indent=2)[:3000] if relevant_map else "Not available"

        # Only use first 2000 chars of reference code
        ref_text = reference_code[:2000] if reference_code else ""

        # Include relevant section of knowledge base (first 3000 chars)
        knowledge_text = knowledge[:3000] if knowledge else "Not available"

        # Include any patterns learned from the user's manual edits
        if learned_patterns:
            patterns_text = "\n".join(f"  ✅ {p}" for p in learned_patterns)
            learned_section = f"""
══════════════════════════════════════════
RULES LEARNED FROM PREVIOUS HUMAN EDITS
(The engineer manually corrected earlier versions — follow these exactly)
══════════════════════════════════════════
{patterns_text}
"""
        else:
            learned_section = ""

        return f"""
Generate a complete Python test file for the following Nayax POS flow.

══════════════════════════════════════════
NOVA 55F SYSTEM KNOWLEDGE
══════════════════════════════════════════
Use this official documentation to understand exactly how the system works,
what buttons are called, and how each flow behaves:

{knowledge_text}

══════════════════════════════════════════
FLOW: {flow_name}
══════════════════════════════════════════
Description: {flow_description}

Steps:
{steps_text}

Critical Notes (MUST handle these correctly):
{notes_text}

══════════════════════════════════════════
APP MAP — Relevant Screens
══════════════════════════════════════════
{map_text}

══════════════════════════════════════════
REFERENCE CODE (match this style exactly)
══════════════════════════════════════════
{ref_text}
{learned_section}
══════════════════════════════════════════
YOUR TASK:
══════════════════════════════════════════
Write a complete Python test file for the "{flow_name}" flow.

The file must:
1. Have a module docstring explaining the flow being tested
2. Import: import time, import sys, and sys.stdout.reconfigure(encoding='utf-8')
3. Define all helper functions needed (copy _dismiss_any_dialog, _go_to_main patterns)
4. Have a run(device, log) function that tests every aspect of this flow
5. Include at least 5-8 individual test checks for this flow
6. Use the exact resource IDs from the app map above
7. Handle edge cases (e.g. dialogs, scrolling, element not found)
8. Return the results list from run()

Return ONLY the Python code — no markdown, no explanation.
"""

    def _extract_relevant_map(self, flow_id: str, app_map: dict) -> dict:
        """
        Extract only the parts of the app map relevant to this flow.
        This reduces the token cost — we don't need the full map for one flow.
        """
        # Keywords per flow that map to relevant screen keys
        flow_keywords = {
            "trading_day":      ["tables_tab", "hamburger_tables", "trading"],
            "process_purchase": ["main_catalog", "modifier", "payment", "charge"],
            "refund":           ["main_catalog", "three_dots", "refund"],
            "attendance_clock": ["hamburger_catalog", "attendance"],
            "assign_customer":  ["three_dots", "customer"],
            "sms_notifications":["three_dots", "sms", "hamburger_catalog"],
            "x_report":         ["hamburger_catalog", "report"],
            "z_report":         ["hamburger_catalog", "report"],
            "periodic_report":  ["hamburger_catalog", "report"],
            "product_report":   ["hamburger_catalog", "report"],
        }

        keywords = flow_keywords.get(flow_id, [])
        if not keywords:
            return app_map  # return everything if no keywords

        relevant = {}
        for key, data in app_map.items():
            if any(kw in key.lower() for kw in keywords):
                relevant[key] = data

        return relevant if relevant else app_map

    def _load_app_map(self) -> dict:
        """Load the app map generated by FlowExplorerAgent."""
        app_map = self.load_json("app_map.json")
        if not app_map:
            self.log.warning(
                "  app_map.json not found — run FlowExplorerAgent first.\n"
                "  Continuing without app map (Claude will use known IDs)."
            )
        return app_map

    def _load_reference_code(self) -> str:
        """Load existing test code as a style reference for Claude."""
        # Use transaction_tests.py as the style reference since it's most complete
        ref_path = BASE_DIR / "tests" / "transaction_tests.py"
        if ref_path.exists():
            return ref_path.read_text(encoding="utf-8")[:3000]
        return ""

    def _load_knowledge(self) -> str:
        """Load the Nova 55F system knowledge base."""
        knowledge_path = OUTPUT_DIR / "nova_55f_knowledge.txt"
        if knowledge_path.exists():
            self.log.info("  Loaded Nova 55F knowledge base")
            return knowledge_path.read_text(encoding="utf-8")
        self.log.warning(
            "  nova_55f_knowledge.txt not found in agent_output/.\n"
            "  Tests will be generated without system knowledge context."
        )
        return ""

    def _clean_code(self, raw: str) -> str:
        """Remove markdown code fences from Claude's response."""
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            # Find start (after opening ```) and end (before closing ```)
            start = 1
            end = len(lines)
            for i in range(len(lines) - 1, 0, -1):
                if lines[i].strip() == "```":
                    end = i
                    break
            text = "\n".join(lines[start:end])
        return text

    def _create_generated_init(self, generated_files: list):
        """Create __init__.py in tests/generated/ so tests are importable."""
        init_path = self.generated_dir / "__init__.py"
        imports = "\n".join(
            f"# from .{f.stem} import run as run_{f.stem}"
            for f in generated_files
        )
        content = f"""\"\"\"
Auto-generated test files from TestGeneratorAgent.
You can edit these files — the agent will learn from your changes.
Run learn_from_edits() before regenerating to apply your lessons.

Generated files:
{chr(10).join(f'  - {f.name}' for f in generated_files)}
\"\"\"

{imports}
"""
        init_path.write_text(content, encoding="utf-8")

    # ─────────────────────────────────────────────────────────────
    # LEARNING SYSTEM — learn from your manual edits
    # ─────────────────────────────────────────────────────────────

    def learn_this(self, pattern: str, flow_id: str = "global"):
        """
        Save a single lesson right now — no diff, no file comparison needed.

        Use this to capture a rule the moment you discover it, whether during
        a conversation, a debugging session, or any time you say
        "always do X" or "never do Y" about the tests.

        Args:
            pattern:  The rule to remember. Plain English is fine.
                      e.g. "Always wait 2s after tapping the refund button"
            flow_id:  Which flow this applies to. Use "global" for rules that
                      apply to all tests. Defaults to "global".

        Example:
            agent.learn_this("Attendance clock requires 7 scroll iterations, not 3")
            agent.learn_this("Use resource ID ecr:id/Refund.List", flow_id="refund")
        """
        self._save_learned_pattern(flow_id, [pattern])
        self.log.info(f"  ✅ Learned instantly: [{flow_id}] {pattern}")

    def _save_snapshot(self, flow_id: str, code: str):
        """
        Save the originally generated code as a snapshot.
        Only saves if no snapshot exists yet — so your edits are preserved
        as the new baseline after you run learn_from_edits().
        """
        snapshot_path = self.snapshots_dir / f"test_{flow_id}.py.original"
        if not snapshot_path.exists():
            snapshot_path.write_text(code, encoding="utf-8")
            self.log.info(f"  Snapshot saved: {snapshot_path.name}")

    def _load_learned_patterns(self) -> dict:
        """Load all patterns learned from previous manual edits."""
        if self.learned_patterns_file.exists():
            try:
                return json.loads(self.learned_patterns_file.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_learned_pattern(self, flow_id: str, patterns: list):
        """Add new learned patterns for a flow and save to disk."""
        all_patterns = self._load_learned_patterns()
        if flow_id not in all_patterns:
            all_patterns[flow_id] = []
        for p in patterns:
            if p not in all_patterns[flow_id]:
                all_patterns[flow_id].append(p)
        self.learned_patterns_file.write_text(
            json.dumps(all_patterns, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        self.log.info(f"  Saved {len(patterns)} learned pattern(s) for '{flow_id}'")

    def learn_from_edits(self) -> dict:
        """
        Scan all generated test files, compare each to its original snapshot,
        and ask Claude to extract rules from the differences.

        This is what makes the agent smarter over time — every time you
        manually fix something in a test, run this and the agent will
        remember your fix for next time.

        Returns:
            Dict of {flow_id: [list of learned pattern strings]}
        """
        self.section("Learning from your manual edits")
        learned = {}

        for flow in NOVA_55F_FLOWS:
            flow_id = flow["id"]
            current_path = self.generated_dir / f"test_{flow_id}.py"
            snapshot_path = self.snapshots_dir / f"test_{flow_id}.py.original"

            if not current_path.exists() or not snapshot_path.exists():
                continue

            current_code = current_path.read_text(encoding="utf-8")
            original_code = snapshot_path.read_text(encoding="utf-8")

            if current_code.strip() == original_code.strip():
                self.log.info(f"  No edits detected: test_{flow_id}.py")
                continue

            # Compute the diff between original and edited
            diff_lines = list(difflib.unified_diff(
                original_code.splitlines(),
                current_code.splitlines(),
                fromfile="original",
                tofile="your_edit",
                lineterm="",
            ))
            diff_text = "\n".join(diff_lines[:120])  # Cap size to control cost

            self.log.info(f"  Edits found in test_{flow_id}.py — extracting patterns")

            prompt = f"""A QA engineer manually edited an auto-generated test file for the "{flow['name']}" flow on the Nayax POS.

Analyze the diff below and extract 2-5 specific, actionable rules that should be applied when generating this test in the future.

DIFF (lines starting with - were removed, + were added):
{diff_text}

Respond with a JSON list of short rule strings. Each rule must be specific enough to act on.
Example: ["Always wait 2 seconds after tapping the refund button before asserting", "Use resource ID ecr:id/Refund.List instead of device(text='Refund')"]

Return ONLY the JSON list. No explanation, no markdown fences.
"""
            raw = self.ask(prompt, model=MODEL_FAST, max_tokens=512)

            try:
                text = raw.strip()
                if text.startswith("```"):
                    text = "\n".join(text.splitlines()[1:-1])
                patterns = json.loads(text)
                if isinstance(patterns, list) and patterns:
                    self._save_learned_pattern(flow_id, patterns)
                    learned[flow_id] = patterns
                    self.log.info(f"  ✓ Learned {len(patterns)} pattern(s) from test_{flow_id}.py")
                    # Update snapshot so next run only picks up NEW edits
                    snapshot_path.write_text(current_code, encoding="utf-8")
            except Exception as e:
                self.log.error(f"  Failed to extract patterns for {flow_id}: {e}")

        # ── Also scan the hand-written flow files ─────────────────────────
        self.section("Checking hand-written flow files")
        for entry in FLOW_FILES:
            file_id = entry["id"]
            file_path = entry["path"]
            snapshot_path = self.snapshots_dir / f"{file_id}.py.original"

            if not file_path.exists():
                continue

            current_code = file_path.read_text(encoding="utf-8")

            if not snapshot_path.exists():
                # First time we've seen this file — save baseline, nothing to learn yet
                snapshot_path.write_text(current_code, encoding="utf-8")
                self.log.info(f"  Baseline saved for {file_id}.py (edits tracked from now on)")
                continue

            original_code = snapshot_path.read_text(encoding="utf-8")

            if current_code.strip() == original_code.strip():
                self.log.info(f"  No edits detected: {file_id}.py")
                continue

            diff_lines = list(difflib.unified_diff(
                original_code.splitlines(),
                current_code.splitlines(),
                fromfile="original",
                tofile="your_edit",
                lineterm="",
            ))
            diff_text = "\n".join(diff_lines[:120])

            self.log.info(f"  Edits found in {file_id}.py — extracting patterns")

            prompt = f"""A QA engineer manually edited a Nayax POS test file called "{file_id}.py".

Analyze the diff below and extract 2-5 specific, actionable rules that should be applied when writing tests for these flows in the future.

DIFF (lines starting with - were removed, + were added):
{diff_text}

Respond with a JSON list of short rule strings. Each rule must be specific enough to act on.
Return ONLY the JSON list. No explanation, no markdown fences.
"""
            raw = self.ask(prompt, model=MODEL_FAST, max_tokens=512)

            try:
                text = raw.strip()
                if text.startswith("```"):
                    text = "\n".join(text.splitlines()[1:-1])
                patterns = json.loads(text)
                if isinstance(patterns, list) and patterns:
                    self._save_learned_pattern(file_id, patterns)
                    learned[file_id] = patterns
                    self.log.info(f"  ✓ Learned {len(patterns)} pattern(s) from {file_id}.py")
                    snapshot_path.write_text(current_code, encoding="utf-8")
            except Exception as e:
                self.log.error(f"  Failed to extract patterns for {file_id}: {e}")

        self.section("Learning complete")
        total = sum(len(v) for v in learned.values())
        self.log.info(f"  Extracted {total} pattern(s) across {len(learned)} file(s)")
        self.log.info(f"  Saved to: {self.learned_patterns_file.name}")
        self.cost_summary()
        return learned

    def regenerate_with_learning(self, flow_id: str = None) -> list:
        """
        Learn from your edits first, then regenerate test(s) with the lessons applied.

        Args:
            flow_id: Regenerate only this one flow (e.g. "refund").
                     If None, regenerates ALL flows.

        Returns:
            List of paths to the regenerated test files.
        """
        # Step 1: Learn from any manual edits you made
        self.learn_from_edits()

        # Step 2: Regenerate using the learned patterns
        if flow_id:
            flows = [f for f in NOVA_55F_FLOWS if f["id"] == flow_id]
        else:
            flows = NOVA_55F_FLOWS

        app_map = self._load_app_map()
        reference_code = self._load_reference_code()
        knowledge = self._load_knowledge()

        generated_files = []
        for flow in flows:
            self.section(f"Regenerating: {flow['name']}")
            try:
                # Delete the old snapshot so a new one is saved after regeneration
                old_snapshot = self.snapshots_dir / f"test_{flow['id']}.py.original"
                if old_snapshot.exists():
                    old_snapshot.unlink()

                path = self.generate_for_flow(
                    flow_name=flow["name"],
                    flow_id=flow["id"],
                    flow_steps=flow["steps"],
                    flow_description=flow["description"],
                    critical_notes=flow.get("critical_notes", []),
                    app_map=app_map,
                    reference_code=reference_code,
                    knowledge=knowledge,
                )
                generated_files.append(path)
            except Exception as e:
                self.log.error(f"  Failed to regenerate '{flow['name']}': {e}")

        self.section("Regeneration complete")
        self.log.info(f"  {len(generated_files)} file(s) regenerated with learned patterns applied")
        return generated_files
