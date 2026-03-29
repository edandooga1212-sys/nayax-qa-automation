"""
flow_explorer.py — Agent 1: The Mapper
========================================
The Flow Explorer connects to the real device, navigates every screen,
reads every button and menu item, and asks Claude "what is this screen,
what elements does it have, and where does each element lead?"

The result is a complete JSON map of the entire Nayax POS app that all
other agents use as their source of truth.

WHY THIS AGENT MATTERS:
-----------------------
The #1 problem with UI automation is that test code breaks when the
app updates. Button IDs change, menus get restructured, new dialogs appear.
This agent solves that by RE-MAPPING the app before every test run,
so your tests always know the CURRENT state of the app — not the state
from 3 months ago when the test was written.

WHAT CLAUDE DOES HERE:
-----------------------
Claude receives:
  1. A screenshot (PNG) — Claude sees the visual layout
  2. The UI element XML dump — Claude reads exact IDs and properties
  3. A prompt asking "what is this screen? list every element"

Claude returns a structured JSON describing:
  - Screen name
  - Every visible element (text, resource-id, is clickable)
  - Navigation hints (where does tapping each element lead?)
  - Any alerts or dialogs present

HOW IT EXPLORES:
-----------------
  1. Start at the main catalog screen
  2. Take screenshot + UI dump → ask Claude to analyze
  3. Claude identifies all interactive elements
  4. For each hamburger menu: open it → analyze → close it
  5. For each tab: switch to it → analyze
  6. For each menu item: tap it → analyze → go back
  7. Save everything to agent_output/app_map.json

USAGE:
------
  from agents import FlowExplorerAgent
  agent = FlowExplorerAgent(device_serial="af8e6020")
  app_map = agent.explore()
  # app_map is now a complete dict of every screen and element
"""

import time
import json
from .base_agent import BaseAgent, MODEL_SMART, OUTPUT_DIR


# ─────────────────────────────────────────────────────────────
# SYSTEM PROMPT — defines Claude's role for this agent
# ─────────────────────────────────────────────────────────────
# A system prompt is like a job description you give Claude before the
# conversation starts. It shapes how Claude interprets every question.

EXPLORER_SYSTEM = """
You are an expert Android UI analyst specializing in POS (Point of Sale) systems.
Your job is to analyze screenshots and XML UI dumps from the Nayax Nova 55F
Android POS device and produce accurate, structured descriptions of every screen.

You ALWAYS respond with valid JSON only. No explanation before or after — just JSON.

For each screen analysis, respond with exactly this structure:
{
  "screen_name": "string — descriptive name of this screen",
  "screen_type": "main_catalog | hamburger_menu | tab_screen | dialog | payment | report | settings | other",
  "description": "one sentence describing what this screen does",
  "elements": [
    {
      "text": "exact text visible on the element (empty string if icon only)",
      "resource_id": "the resource-id from XML, e.g. ecr:id/Other.MainButton",
      "type": "button | text | icon | tab | menu_item | input | toggle | label",
      "clickable": true or false,
      "visible": true,
      "leads_to": "what screen/action tapping this element causes (your best guess)",
      "notes": "any important notes about this element (e.g. only visible when day is open)"
    }
  ],
  "navigation_hints": [
    "string — any navigation facts about this screen (e.g. 'hamburger menu has 2 separate menus depending on active tab')"
  ],
  "alerts": [
    "string — any dialogs, toasts, or warning messages currently visible"
  ]
}

IMPORTANT RULES:
- If you see Hebrew text, include it as-is in the text field
- Resource IDs always follow pattern: package:id/name (e.g. ecr:id/Phone.ItemsGrid)
- If the XML shows an element but it's not visible in the screenshot, mark visible: false
- Be thorough — list EVERY element, even small icons
- For the main catalog screen, the hamburger menu button is ecr:id/Other.TopBarMenuBtn
"""


class FlowExplorerAgent(BaseAgent):
    """
    Agent 1: Maps every screen, menu, and element in the Nayax POS app.

    Attributes:
        app_map: The growing dictionary of all discovered screens.
                 Structure: { "screen_key": { screen analysis dict } }
        visited: Set of screen names already explored (avoids infinite loops)
    """

    def __init__(self, device_serial: str = "af8e6020"):
        super().__init__("FlowExplorer", device_serial)
        self.app_map  = {}      # the complete map we're building
        self.visited  = set()   # screens we've already explored

    # ─────────────────────────────────────────────────────────────
    # MAIN ENTRY POINT
    # ─────────────────────────────────────────────────────────────

    def explore(self) -> dict:
        """
        Run the full exploration. Returns the complete app map dict.

        This is the main method you call. It orchestrates the entire
        exploration sequence from start to finish.
        """
        self.section("PHASE 1 — Launch app and reach main screen")
        self._launch_app()

        self.section("PHASE 2 — Analyze main catalog screen")
        self._analyze_current_screen("main_catalog")

        self.section("PHASE 3 — Explore Catalog tab hamburger menu")
        self._explore_catalog_hamburger()

        self.section("PHASE 4 — Explore Tables tab")
        self._explore_tables_tab()

        self.section("PHASE 5 — Explore payment screen")
        self._explore_payment_screen()

        self.section("PHASE 6 — Explore three-dots context menu")
        self._explore_three_dots_menu()

        self.section("PHASE 7 — Save complete app map")
        self._save_map()

        self.cost_summary()
        return self.app_map

    # ─────────────────────────────────────────────────────────────
    # EXPLORATION METHODS
    # ─────────────────────────────────────────────────────────────

    def _launch_app(self):
        """Force-stop and restart the app, wait for main screen."""
        self.log.info("  Launching Nayax POS app...")
        self.device.app_stop("com.nayax.pos")
        time.sleep(2)
        self.device.app_start("com.nayax.pos", ".features.splash.SplashActivity")

        for attempt in range(30):
            time.sleep(1)
            self._dismiss_dialogs()
            if self.device(resourceId="ecr:id/Phone.ItemsGrid").exists:
                self.log.info("  App ready — main catalog screen visible ✓")
                return
            if attempt % 5 == 0:
                self.log.info(f"  Waiting for app... ({attempt}s)")

        self.log.warning("  App may not have fully loaded — proceeding anyway")

    def _dismiss_dialogs(self):
        """Dismiss any blocking dialogs so we can explore freely."""
        for text in ["Close", "סגור", "לא", "OK", "Cancel", "ביטול"]:
            if self.device(text=text).exists:
                self.device(text=text).click()
                time.sleep(0.5)

    def _analyze_current_screen(self, screen_key: str) -> dict:
        """
        Analyze whatever is currently on the device screen.

        This is the core method that:
          1. Takes a screenshot (Claude sees the visual)
          2. Gets the UI XML dump (Claude reads element IDs)
          3. Asks Claude: "what is on this screen?"
          4. Parses Claude's JSON response
          5. Stores it in self.app_map under screen_key

        Args:
            screen_key: Unique identifier for this screen in the map
                        e.g. "main_catalog", "hamburger_catalog_tab", etc.

        Returns:
            The analysis dict for this screen.
        """
        if screen_key in self.visited:
            self.log.info(f"  Already analyzed: {screen_key} — skipping")
            return self.app_map.get(screen_key, {})

        self.log.info(f"  Analyzing screen: {screen_key}")
        self.visited.add(screen_key)

        # Get visual screenshot — Claude can see this like a human would
        screenshot_b64 = self.screenshot()

        # Get XML element tree — Claude reads the technical structure
        ui_xml = self.ui_dump()

        # Truncate XML if it's very long (to fit in context window).
        # 15,000 chars is roughly the right balance of detail vs. token cost.
        if len(ui_xml) > 15000:
            ui_xml = ui_xml[:15000] + "\n... [truncated]"

        # Build the prompt — give Claude all the context it needs
        prompt = f"""
Analyze this screen from the Nayax Nova 55F POS device.

SCREEN KEY (what I'm calling this screen): {screen_key}

UI XML HIERARCHY:
{ui_xml}

Now look at the screenshot and the XML above.
Return a complete JSON analysis of this screen with every element listed.
Remember: respond ONLY with valid JSON, nothing else.
"""

        # Ask Claude — pass the screenshot as an image so Claude can SEE it
        raw_response = self.ask(
            prompt=prompt,
            system=EXPLORER_SYSTEM,
            model=MODEL_SMART,        # Use Opus for visual analysis
            image_b64=screenshot_b64, # Claude sees the screenshot
            use_thinking=True,        # Claude reasons before answering
            max_tokens=4096,
            stream=False,
        )

        # Parse Claude's JSON response
        analysis = self._parse_json_response(raw_response, screen_key)

        # Store in the app map
        self.app_map[screen_key] = analysis
        self.log.info(
            f"  Mapped: '{analysis.get('screen_name', screen_key)}' "
            f"({len(analysis.get('elements', []))} elements)"
        )

        return analysis

    def _explore_catalog_hamburger(self):
        """
        Open the Catalog tab hamburger menu and analyze all its items.
        Then navigate into each menu item's screen and analyze those too.
        """
        # Make sure we're on the catalog tab
        tabs = self.device(resourceId="ecr:id/NayaxTabLayout.Text")
        if tabs.count >= 1:
            tabs[0].click()
            time.sleep(1)

        # Open hamburger menu
        hamburger = self.device(resourceId="ecr:id/Other.TopBarMenuBtn")
        if not hamburger.exists:
            self.log.warning("  Hamburger not found on Catalog tab")
            return

        hamburger.click()
        time.sleep(1)

        # Analyze the open menu
        self._analyze_current_screen("hamburger_catalog_tab")

        # Read what menu items Claude found
        catalog_menu = self.app_map.get("hamburger_catalog_tab", {})
        menu_items   = [
            el for el in catalog_menu.get("elements", [])
            if el.get("type") == "menu_item" and el.get("clickable")
        ]

        self.log.info(f"  Found {len(menu_items)} catalog menu items")

        # Explore each menu item
        for item in menu_items:
            item_text = item.get("text", "unknown")
            screen_key = f"catalog_menu__{item_text.replace(' ', '_').lower()}"

            if screen_key in self.visited:
                continue

            self.log.info(f"  Exploring menu item: '{item_text}'")

            # Re-open menu (it closes after each tap)
            if not self.device(text=item_text).exists:
                # Re-open hamburger
                self.device.press("back")
                time.sleep(0.5)
                self._dismiss_dialogs()
                tabs = self.device(resourceId="ecr:id/NayaxTabLayout.Text")
                if tabs.count >= 1:
                    tabs[0].click()
                    time.sleep(0.5)
                hamburger = self.device(resourceId="ecr:id/Other.TopBarMenuBtn")
                if hamburger.exists:
                    hamburger.click()
                    time.sleep(1)

            # Tap the menu item
            if self.device(text=item_text).exists:
                self.device(text=item_text).click()
                time.sleep(2)
                self._analyze_current_screen(screen_key)
                # Go back to main screen
                self.device.press("back")
                time.sleep(1)
                self._dismiss_dialogs()

        # Close menu and return to main screen
        self.device.press("back")
        time.sleep(0.5)
        self._dismiss_dialogs()

    def _explore_tables_tab(self):
        """
        Switch to the Tables tab, open its hamburger menu,
        and analyze all Trading Day related items.
        """
        tabs = self.device(resourceId="ecr:id/NayaxTabLayout.Text")
        if tabs.count < 2:
            self.log.warning("  Tables tab not found")
            return

        # Switch to Tables tab
        tabs[1].click()
        time.sleep(1)
        self._analyze_current_screen("tables_tab_main")

        # Open Tables tab hamburger
        hamburger = self.device(resourceId="ecr:id/Other.TopBarMenuBtn")
        if hamburger.exists:
            hamburger.click()
            time.sleep(1)

            # Scroll up — Tables menu opens in the middle; Trading Day is at top
            self.device.swipe(360, 400, 360, 900, duration=0.4)
            time.sleep(0.5)

            self._analyze_current_screen("hamburger_tables_tab")

        # Close and return to catalog tab
        self.device.press("back")
        time.sleep(0.5)
        self._dismiss_dialogs()
        tabs = self.device(resourceId="ecr:id/NayaxTabLayout.Text")
        if tabs.count >= 1:
            tabs[0].click()
            time.sleep(1)

    def _explore_payment_screen(self):
        """
        Add an item to the cart and open the payment screen to map it.
        This covers all payment methods and payment screen elements.
        """
        self.log.info("  Adding item to reach payment screen...")

        # Add item to cart
        try:
            # Find and tap a catalog item
            item = self.device(resourceId="ecr:id/CatalogGridItem.Text")
            if not item.exists:
                self.log.warning("  No catalog items found — skipping payment screen")
                return

            item.click()
            time.sleep(2)

            # Handle modifier screen if it appears
            if self.device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
                self._analyze_current_screen("modifier_screen")
                # Select first modifier option if required
                modifier = self.device(resourceId="ecr:id/Modifiers.DefaultModifierItemImpl_1")
                if modifier.exists:
                    modifier.click()
                    time.sleep(0.5)
                self.device(resourceId="ecr:id/ModifiersScreen.AddItemButton").click()
                time.sleep(2)

            self._dismiss_dialogs()

            # Tap the charge button
            charge_btn = self.device(resourceId="ecr:id/Other.MainButton")
            if charge_btn.exists:
                charge_btn.click()
                time.sleep(2)
                self._analyze_current_screen("payment_screen")

                # Analyze tip screen
                tip_btn = self.device(resourceId="ecr:id/PaymentScreen.TipsBtn")
                if tip_btn.exists:
                    tip_btn.click()
                    time.sleep(2)
                    self._analyze_current_screen("tip_screen")
                    self.device.press("back")
                    time.sleep(1)
                    self._dismiss_dialogs()

                # Close payment screen
                close = self.device(resourceId="ecr:id/PaymentScreen.ClosePhonePaymentBtn")
                if close.exists:
                    close.click()
                    time.sleep(1)

        except Exception as e:
            self.log.warning(f"  Payment screen exploration failed: {e}")

        self._dismiss_dialogs()

    def _explore_three_dots_menu(self):
        """
        Open the three-dots context menu and analyze all its options
        (Refund Item, Add Customer, Customer Group, SMS, etc.)
        """
        self.log.info("  Opening three-dots context menu...")

        # Make sure we have an item in cart
        if not self.device(resourceId="ecr:id/Cart.Menu").exists:
            # Add an item first
            item = self.device(resourceId="ecr:id/CatalogGridItem.Text")
            if item.exists:
                item.click()
                time.sleep(2)
                if self.device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists:
                    modifier = self.device(resourceId="ecr:id/Modifiers.DefaultModifierItemImpl_1")
                    if modifier.exists:
                        modifier.click()
                        time.sleep(0.5)
                    self.device(resourceId="ecr:id/ModifiersScreen.AddItemButton").click()
                    time.sleep(2)
                self._dismiss_dialogs()

        # Open three-dots menu
        for res_id in ["ecr:id/Cart.Menu", "ecr:id/CatalogScreen.ThreeDots"]:
            if self.device(resourceId=res_id).exists:
                self.device(resourceId=res_id).click()
                time.sleep(1)
                break

        self._analyze_current_screen("three_dots_menu")

        # Explore each option in the menu
        three_dots_data = self.app_map.get("three_dots_menu", {})
        menu_items = [
            el for el in three_dots_data.get("elements", [])
            if el.get("clickable") and el.get("type") == "menu_item"
        ]

        for item in menu_items[:5]:   # limit to first 5 to keep cost manageable
            item_text = item.get("text", "")
            if not item_text:
                continue

            screen_key = f"three_dots__{item_text.replace(' ', '_').lower()}"
            self.log.info(f"  Exploring three-dots option: '{item_text}'")

            # Re-open three-dots
            if not self.device(text=item_text).exists:
                for res_id in ["ecr:id/Cart.Menu", "ecr:id/CatalogScreen.ThreeDots"]:
                    if self.device(resourceId=res_id).exists:
                        self.device(resourceId=res_id).click()
                        time.sleep(1)
                        break

            if self.device(text=item_text).exists:
                self.device(text=item_text).click()
                time.sleep(2)
                self._analyze_current_screen(screen_key)
                self.device.press("back")
                time.sleep(1)
                self._dismiss_dialogs()

    # ─────────────────────────────────────────────────────────────
    # HELPER METHODS
    # ─────────────────────────────────────────────────────────────

    def _parse_json_response(self, raw: str, fallback_key: str) -> dict:
        """
        Parse Claude's JSON response. Claude should return pure JSON,
        but sometimes adds a markdown code fence (```json ... ```).
        We handle both cases.

        Args:
            raw:          Raw string from Claude
            fallback_key: Used to build a placeholder if parsing fails

        Returns:
            Parsed dict, or a placeholder dict on failure.
        """
        # Strip markdown code fences if present
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            # Remove first line (```json) and last line (```)
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            self.log.warning(f"  JSON parse failed for '{fallback_key}': {e}")
            self.log.debug(f"  Raw response: {raw[:200]}")
            # Return a placeholder so the map isn't broken
            return {
                "screen_name": fallback_key,
                "screen_type": "unknown",
                "description": "Parse failed — re-run explorer to retry",
                "elements": [],
                "navigation_hints": [],
                "alerts": [f"JSON parse error: {str(e)[:100]}"],
            }

    def _save_map(self):
        """Save the complete app map and a human-readable summary."""

        # Full JSON map
        self.save_json(self.app_map, "app_map.json")

        # Human-readable summary
        lines = ["NAYAX POS APP MAP — Generated by FlowExplorerAgent", "=" * 60, ""]
        for screen_key, data in self.app_map.items():
            name     = data.get("screen_name", screen_key)
            desc     = data.get("description", "")
            elements = data.get("elements", [])
            clickable = [e for e in elements if e.get("clickable")]

            lines.append(f"SCREEN: {name}  [{screen_key}]")
            lines.append(f"  {desc}")
            lines.append(f"  Elements total    : {len(elements)}")
            lines.append(f"  Clickable elements: {len(clickable)}")

            for el in clickable:
                text = el.get("text") or "(no text)"
                rid  = el.get("resource_id") or "(no id)"
                leads = el.get("leads_to") or "unknown"
                lines.append(f"    [{el.get('type','?')}]  '{text}'  →  {leads}")
                lines.append(f"             id: {rid}")

            hints = data.get("navigation_hints", [])
            if hints:
                lines.append("  Navigation hints:")
                for h in hints:
                    lines.append(f"    • {h}")

            lines.append("")

        summary_text = "\n".join(lines)
        self.save_text(summary_text, "app_map_summary.txt")

        self.log.info(f"\n  App map complete!")
        self.log.info(f"  Screens mapped : {len(self.app_map)}")
        total_elements = sum(len(v.get('elements',[])) for v in self.app_map.values())
        self.log.info(f"  Total elements : {total_elements}")
        self.log.info(f"  Saved to       : agent_output/app_map.json")
        self.log.info(f"  Summary at     : agent_output/app_map_summary.txt")
