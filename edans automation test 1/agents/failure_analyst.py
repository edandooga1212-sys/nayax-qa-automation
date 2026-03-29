"""
failure_analyst.py — Agent 4: The Debugger
============================================
The Failure Analyst is called when tests fail. It takes all the evidence
(screenshot, error message, test source code, device state) and asks Claude:
"why did this fail, and what is the exact fix?"

WHY THIS AGENT IS CRITICAL:
-----------------------------
Test failures in UI automation are notoriously hard to debug. The error is
usually something like: "AssertionError: element not found" — which tells you
NOTHING about why. Was the element renamed? Is there a dialog blocking it?
Did the app navigate to the wrong screen? Is the resource-ID wrong?

The Failure Analyst collects ALL the evidence and gives Claude everything
it needs to reason about what actually went wrong. Claude can see the
screenshot (what was ACTUALLY on screen), read the test code (what the test
EXPECTED to see), and read the error (what went wrong). This combination
usually gives a very precise diagnosis.

WHAT CLAUDE DOES HERE:
-----------------------
Claude receives:
  1. Screenshot (PNG) — what the device actually showed when the test failed
  2. Test source code — what the test expected and what actions it took
  3. Error message + traceback — what went wrong technically
  4. Device state (current screen, visible elements) — where the device is now
  5. Context from the app map — what element IDs should be correct

Claude responds with:
  - root_cause:    The actual reason the test failed (specific and actionable)
  - diagnosis:     Detailed explanation
  - fix:           The exact code change needed (before/after)
  - confidence:    How confident Claude is (high/medium/low)
  - is_app_bug:    Whether this looks like an app bug vs. test bug

HOW TO USE:
-----------
  from agents import FailureAnalystAgent

  agent = FailureAnalystAgent(device_serial="af8e6020")

  # Analyze one failure
  analysis = agent.analyze_failure(
      test_name="FLOW6: Cash payment flow is accessible",
      error_message="AssertionError: Cash option not visible",
      test_file="tests/nova_flows.py",
  )

  # Analyze all failures from the last run
  report = agent.analyze_last_run_failures()

  # Automatically apply suggested fixes
  agent.apply_fixes(report)
"""

import time
import traceback
from pathlib import Path
from typing import List, Dict, Optional

from .base_agent import BaseAgent, MODEL_SMART, OUTPUT_DIR, BASE_DIR


# ─────────────────────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────────────────────

ANALYST_SYSTEM = """
You are a senior QA automation engineer specializing in Android UI automation
with uiautomator2 and the Nayax Nova 55F POS device.

Your job is to diagnose test failures and provide exact, actionable fixes.

You always respond with valid JSON only. No explanation before or after.

Response structure:
{
  "root_cause": "one sentence — the actual cause of the failure",
  "cause_category": "wrong_element_id | element_not_found | timing | navigation | app_bug | test_logic | dialog_not_dismissed | scroll_needed | unknown",
  "diagnosis": "detailed explanation of what went wrong and why",
  "fix": {
    "description": "what needs to change",
    "before": "the current code that is wrong (exact lines)",
    "after": "the corrected code (exact lines, ready to paste)",
    "file": "which file to edit",
    "line_hint": "approximate line number or function name"
  },
  "confidence": "high | medium | low",
  "is_app_bug": true or false,
  "additional_checks": [
    "other things to verify after applying this fix"
  ],
  "prevention": "how to prevent this class of failure in future tests"
}

CAUSE CATEGORIES explained:
- wrong_element_id     : The resource-id in the test doesn't match the real element
- element_not_found    : Element exists but isn't visible (wrong screen, dialog blocking, etc.)
- timing               : Element exists but test clicked too early — need more sleep()
- navigation           : Test is on the wrong screen before the assertion
- app_bug              : The app itself is broken — not a test issue
- test_logic           : The test's logic is wrong (wrong assertion, wrong flow order)
- dialog_not_dismissed : A dialog appeared and wasn't dismissed — blocked the test
- scroll_needed        : Element exists but is off-screen — need to scroll first

NAYAX-SPECIFIC KNOWLEDGE:
- Two separate hamburger menus: Catalog tab and Tables tab have DIFFERENT menus
- Trading Day must be OPEN for purchase/refund/payment tests to work
- "OPEN DAY" button ID: com.nayax.pos:id/btn_open_cashier
- START SHIFT appears after OPEN DAY — must be tapped too
- Print error dialog may appear after START SHIFT — dismiss with "Close"
- Tables tab menu opens scrolled to MIDDLE — need to swipe UP for Trading Day items
- App is in Hebrew + English — dialogs may show Hebrew text ("לא", "כן", "סגור")
- Store name on test device: "The Chum Bucket"

When providing the "after" fix code:
- Be exact — copy the surrounding context so it's clear where to paste
- Prefer adding _dismiss_any_dialog() and time.sleep() before assertions
- Prefer scroll-then-find patterns over assuming element is visible
- Always explain WHY the fix works, not just WHAT changes
"""


class FailureAnalystAgent(BaseAgent):
    """
    Agent 4: Diagnoses test failures and suggests exact code fixes.

    Attributes:
        analyses: List of all analyses performed this session.
    """

    def __init__(self, device_serial: str = "af8e6020"):
        super().__init__("FailureAnalyst", device_serial)
        self.analyses = []

    # ─────────────────────────────────────────────────────────────
    # MAIN ENTRY POINTS
    # ─────────────────────────────────────────────────────────────

    def analyze_failure(
        self,
        test_name: str,
        error_message: str,
        test_file: str = None,
        take_screenshot: bool = True,
        extra_context: str = "",
    ) -> dict:
        """
        Analyze a single test failure.

        This is the core method. It collects all evidence and sends it to
        Claude for diagnosis.

        Args:
            test_name:       Name of the failed test
                             e.g. "FLOW6: Cash payment flow is accessible"
            error_message:   The exception message + traceback
            test_file:       Path to the test file (optional, used to read source code)
            take_screenshot: Whether to capture device screenshot for analysis
            extra_context:   Any additional context to include in the prompt

        Returns:
            Analysis dict with root_cause, fix, confidence, etc.
        """
        self.section(f"Analyzing failure: {test_name}")

        # ── Collect evidence ──────────────────────────────────────────────

        # 1. Screenshot — Claude sees what was actually on screen
        screenshot_b64 = ""
        if take_screenshot:
            self.log.info("  Capturing screenshot of current device state...")
            screenshot_b64 = self.screenshot()
            # Also save to file for the report
            safe_name = test_name.replace(" ", "_").replace("/", "_")[:50]
            self.screenshot_file(f"failure_{safe_name}.png")

        # 2. Test source code — Claude reads what the test expected
        test_source = ""
        if test_file:
            test_source = self._get_test_source(test_file, test_name)

        # 3. Current device state — what screen is visible right now
        device_state = self._capture_device_state()

        # 4. UI element dump — exact elements currently on screen
        ui_xml = ""
        try:
            ui_xml = self.ui_dump()
            if len(ui_xml) > 8000:
                ui_xml = ui_xml[:8000] + "\n... [truncated]"
        except Exception:
            pass

        # 5. App map context — what element IDs should be correct
        app_map_context = self._get_relevant_map_context(test_name)

        # ── Build the diagnosis prompt ────────────────────────────────────
        prompt = self._build_analysis_prompt(
            test_name=test_name,
            error_message=error_message,
            test_source=test_source,
            device_state=device_state,
            ui_xml=ui_xml,
            app_map_context=app_map_context,
            extra_context=extra_context,
        )

        # ── Ask Claude for diagnosis ──────────────────────────────────────
        # Use Opus (smartest model) because this requires:
        # - Reading and understanding code
        # - Correlating screenshot with code expectations
        # - Reasoning about Android UI state machines
        # - Generating exact code fixes
        self.log.info("  Asking Claude to diagnose the failure...")
        raw_response = self.ask(
            prompt=prompt,
            system=ANALYST_SYSTEM,
            model=MODEL_SMART,         # Opus for best reasoning
            image_b64=screenshot_b64,  # Claude sees the screenshot
            use_thinking=True,         # Thinking helps with complex diagnosis
            stream=False,
            max_tokens=4096,
        )

        # ── Parse and store the analysis ─────────────────────────────────
        analysis = self._parse_analysis(raw_response, test_name)
        analysis["test_name"]     = test_name
        analysis["error_message"] = error_message[:500]  # truncate for storage

        self.analyses.append(analysis)
        self._log_analysis(analysis)

        return analysis

    def analyze_last_run_failures(self) -> dict:
        """
        Load failures from the last QA Decision Agent run and analyze all of them.

        Returns:
            Report dict with all analyses and a summary.
        """
        self.section("Loading last run report")
        run_report = self.load_json("last_run_report.json")

        if not run_report:
            self.log.warning("  No last_run_report.json found — run QADecisionAgent first")
            return {}

        failed_tests = run_report.get("failed_tests", [])
        if not failed_tests:
            self.log.info("  No failures in last run — nothing to analyze!")
            return {"message": "No failures to analyze", "analyses": []}

        self.log.info(f"  Found {len(failed_tests)} failures to analyze")

        # ── Batch identical-error failures ────────────────────────────────
        # If multiple tests fail with the exact same error message, they almost
        # certainly share the same root cause (e.g. "Trading Day Closed" blocked
        # all 49 tests in a past run). Analyze the FIRST one with Opus, then
        # clone that diagnosis to all matching failures — saving N-1 API calls.
        seen_errors: dict = {}   # error_msg → analysis
        all_analyses = []

        for test_name, error_msg in failed_tests:
            # Normalise: strip line numbers / dynamic paths for grouping
            error_key = error_msg[:120].strip()

            if error_key in seen_errors:
                self.log.info(
                    f"  Skipping duplicate-error analysis for: {test_name} "
                    f"(same root cause as earlier failure — reusing diagnosis)"
                )
                cloned = dict(seen_errors[error_key])
                cloned["test_name"]     = test_name
                cloned["error_message"] = error_msg[:500]
                cloned["batched"]       = True   # flag so report can note this
                all_analyses.append(cloned)
                continue

            self.log.info(f"  Analyzing: {test_name}")
            analysis = self.analyze_failure(
                test_name=test_name,
                error_message=error_msg,
                test_file=self._guess_test_file(test_name),
                take_screenshot=False,  # Can't reproduce live failures from a report
            )
            seen_errors[error_key] = analysis
            all_analyses.append(analysis)
            time.sleep(1)  # Small pause between API calls

        # Generate overall report
        report = self._build_failure_report(all_analyses)
        self.save_json(report, "failure_analysis_report.json")
        self._save_human_readable_report(report)
        self.cost_summary()
        return report

    def analyze_live_failure(
        self,
        test_name: str,
        fn,                        # The test function that failed
        error: Exception,
    ) -> dict:
        """
        Analyze a failure WHILE the test is still running, with the device
        in the exact state it was in when it failed.

        This gives the best diagnosis because we can take a real screenshot
        of the exact failure state.

        Args:
            test_name: Name of the failed test
            fn:        The test function (for getting source code)
            error:     The exception that was raised

        Returns:
            Analysis dict.
        """
        import inspect
        error_message = f"{type(error).__name__}: {str(error)}\n"
        error_message += traceback.format_exc()

        # Get source code of the test function
        try:
            test_source = inspect.getsource(fn)
        except Exception:
            test_source = "(source not available)"

        return self.analyze_failure(
            test_name=test_name,
            error_message=error_message,
            take_screenshot=True,   # Device is still in failure state!
            extra_context=f"Test function source:\n{test_source}",
        )

    def apply_fixes(self, report: dict, dry_run: bool = True) -> List[str]:
        """
        Apply the code fixes suggested by Claude to the actual test files.

        Args:
            report:  The failure analysis report from analyze_last_run_failures()
            dry_run: If True, show what WOULD be changed but don't actually change it.
                     Always start with dry_run=True to review before applying.

        Returns:
            List of files that were (or would be) modified.
        """
        modified_files = []
        analyses = report.get("analyses", [])

        for analysis in analyses:
            fix = analysis.get("fix", {})
            if not fix:
                continue

            target_file = fix.get("file", "")
            before_code = fix.get("before", "")
            after_code  = fix.get("after", "")
            description = fix.get("description", "")
            confidence  = analysis.get("confidence", "low")

            if not (target_file and before_code and after_code):
                continue

            # Only auto-apply high-confidence fixes
            if confidence != "high" and not dry_run:
                self.log.info(
                    f"  Skipping low-confidence fix for {analysis.get('test_name', '?')} "
                    f"(confidence: {confidence})"
                )
                continue

            # Find the file
            file_path = self._resolve_test_file(target_file)
            if not file_path or not file_path.exists():
                self.log.warning(f"  File not found: {target_file}")
                continue

            if dry_run:
                self.log.info(f"\n  [DRY RUN] Would fix in: {file_path.name}")
                self.log.info(f"  Test    : {analysis.get('test_name', '?')}")
                self.log.info(f"  Fix     : {description}")
                self.log.info(f"  Confidence: {confidence}")
                self.log.info(f"  BEFORE:\n    {before_code[:200]}")
                self.log.info(f"  AFTER:\n    {after_code[:200]}")
                modified_files.append(str(file_path))
            else:
                # Apply the fix
                try:
                    content = file_path.read_text(encoding="utf-8")
                    if before_code in content:
                        new_content = content.replace(before_code, after_code, 1)
                        file_path.write_text(new_content, encoding="utf-8")
                        self.log.info(f"  ✓ Fixed: {file_path.name} — {description}")
                        modified_files.append(str(file_path))
                    else:
                        self.log.warning(
                            f"  Could not find the 'before' code in {file_path.name} "
                            f"— fix may need manual application"
                        )
                except Exception as e:
                    self.log.error(f"  Failed to apply fix to {file_path.name}: {e}")

        if dry_run and modified_files:
            self.log.info(
                f"\n  Dry run complete. {len(modified_files)} fixes ready to apply."
                f"\n  Call apply_fixes(report, dry_run=False) to apply them."
            )

        return modified_files

    # ─────────────────────────────────────────────────────────────
    # EVIDENCE COLLECTION
    # ─────────────────────────────────────────────────────────────

    def _capture_device_state(self) -> dict:
        """Capture the current state of the device for context."""
        try:
            device = self.device
            return {
                "main_screen_visible":    device(resourceId="ecr:id/Phone.ItemsGrid").exists,
                "close_screen_visible":   device(resourceId="com.nayax.pos:id/btn_open_cashier").exists,
                "hamburger_visible":      device(resourceId="ecr:id/Other.TopBarMenuBtn").exists,
                "payment_screen_visible": device(resourceId="ecr:id/PaymentMethodsScreenPhone.PaymentMethodsList").exists,
                "modifier_screen_visible":device(resourceId="ecr:id/ModifiersScreen.AddItemButton").exists,
                "dialog_texts": [
                    t for t in ["OK", "Close", "Cancel", "לא", "כן", "סגור"]
                    if device(text=t).exists
                ],
                "current_text_elements": [
                    el.get_text() for el in
                    device(className="android.widget.TextView")[:10]
                    if el.get_text()
                ],
            }
        except Exception as e:
            return {"error": str(e)}

    def _get_test_source(self, test_file: str, test_name: str) -> str:
        """
        Read the source code of the test file.
        Tries to extract just the relevant function if possible.

        Args:
            test_file: Path to the test file
            test_name: Name of the failed test (to find the right function)

        Returns:
            Source code string (full file or relevant portion).
        """
        file_path = self._resolve_test_file(test_file)
        if not file_path or not file_path.exists():
            return f"(file not found: {test_file})"

        source = file_path.read_text(encoding="utf-8")

        # Try to extract just the relevant test function
        # Test names follow pattern: "FLOW6: Cash payment..." → look for "cash"
        keywords = test_name.lower().replace(":", "").split()[:3]
        lines    = source.splitlines()

        # Find lines containing a def that matches keywords
        for i, line in enumerate(lines):
            if line.strip().startswith("def test_") and any(kw in line.lower() for kw in keywords):
                # Extract ~30 lines from this function
                end = min(i + 40, len(lines))
                return "\n".join(lines[max(0, i-2):end])

        # If we can't find the specific function, return truncated full file
        return source[:3000] + "\n... [truncated]"

    def _get_relevant_map_context(self, test_name: str) -> str:
        """Load relevant portions of the app map for this test's context."""
        app_map = self.load_json("app_map.json")
        if not app_map:
            return ""

        # Keywords to find relevant screens
        name_lower = test_name.lower()
        relevant   = {}

        for screen_key, data in app_map.items():
            if any(kw in name_lower for kw in screen_key.lower().split("_")):
                relevant[screen_key] = {
                    "screen_name": data.get("screen_name"),
                    "elements": [
                        {"text": e.get("text"), "resource_id": e.get("resource_id")}
                        for e in data.get("elements", [])
                        if e.get("clickable")
                    ][:10]  # First 10 clickable elements
                }

        if not relevant:
            return ""

        import json
        return json.dumps(relevant, indent=2)[:2000]

    # ─────────────────────────────────────────────────────────────
    # PROMPT BUILDING
    # ─────────────────────────────────────────────────────────────

    def _build_analysis_prompt(
        self, test_name, error_message, test_source,
        device_state, ui_xml, app_map_context, extra_context
    ) -> str:
        """Build the complete prompt for failure analysis."""

        return f"""
A test has FAILED on the Nayax Nova 55F POS device. Diagnose the failure and provide an exact fix.

══════════════════════════════════════════
FAILED TEST: {test_name}
══════════════════════════════════════════

ERROR MESSAGE:
{error_message[:1000]}

══════════════════════════════════════════
TEST SOURCE CODE (what the test was doing):
══════════════════════════════════════════
{test_source[:2000] if test_source else "(not available)"}

══════════════════════════════════════════
DEVICE STATE (when failure occurred):
══════════════════════════════════════════
{device_state}

══════════════════════════════════════════
UI ELEMENTS CURRENTLY ON SCREEN (XML):
══════════════════════════════════════════
{ui_xml[:4000] if ui_xml else "(not available)"}

══════════════════════════════════════════
APP MAP CONTEXT (verified element IDs):
══════════════════════════════════════════
{app_map_context if app_map_context else "(not available)"}

{f'══════════════════════════════════════════{chr(10)}ADDITIONAL CONTEXT:{chr(10)}{extra_context[:500]}' if extra_context else ""}

══════════════════════════════════════════
Look at the screenshot above (what was ACTUALLY on the device screen).
Look at the error and the test code.
Diagnose exactly why the test failed and provide the precise code fix.
Respond ONLY with valid JSON.
"""

    # ─────────────────────────────────────────────────────────────
    # PARSING + REPORTING
    # ─────────────────────────────────────────────────────────────

    def _parse_analysis(self, raw: str, test_name: str) -> dict:
        """Parse Claude's JSON analysis response."""
        import json
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            self.log.warning(f"  Analysis JSON parse failed: {e}")
            return {
                "root_cause":      "Could not parse Claude's response",
                "cause_category":  "unknown",
                "diagnosis":       raw[:500],
                "fix":             {},
                "confidence":      "low",
                "is_app_bug":      False,
                "additional_checks": [],
                "prevention":      "",
            }

    def _log_analysis(self, analysis: dict):
        """Print the analysis summary to the log."""
        self.log.info(f"\n  DIAGNOSIS:")
        self.log.info(f"  Root cause  : {analysis.get('root_cause', '?')}")
        self.log.info(f"  Category    : {analysis.get('cause_category', '?')}")
        self.log.info(f"  Confidence  : {analysis.get('confidence', '?')}")
        self.log.info(f"  App bug?    : {analysis.get('is_app_bug', False)}")

        fix = analysis.get("fix", {})
        if fix.get("description"):
            self.log.info(f"  Fix needed  : {fix['description']}")
            self.log.info(f"  In file     : {fix.get('file', '?')}")

        for check in analysis.get("additional_checks", []):
            self.log.info(f"  Also check  : {check}")

    def _build_failure_report(self, analyses: List[dict]) -> dict:
        """Build a structured report from all analyses."""
        by_category   = {}
        app_bugs       = []
        high_conf      = []

        for a in analyses:
            cat = a.get("cause_category", "unknown")
            by_category.setdefault(cat, []).append(a.get("test_name", "?"))

            if a.get("is_app_bug"):
                app_bugs.append(a.get("test_name", "?"))

            if a.get("confidence") == "high" and a.get("fix", {}).get("after"):
                high_conf.append(a)

        return {
            "total_analyzed":      len(analyses),
            "by_category":         by_category,
            "app_bugs_detected":   app_bugs,
            "auto_fixable":        len(high_conf),
            "analyses":            analyses,
        }

    def _save_human_readable_report(self, report: dict):
        """Save a human-readable failure report."""
        lines = [
            "FAILURE ANALYSIS REPORT",
            "=" * 60,
            f"Total analyzed  : {report['total_analyzed']}",
            f"Auto-fixable    : {report['auto_fixable']} (high confidence)",
            f"App bugs found  : {len(report['app_bugs_detected'])}",
            "",
            "FAILURES BY CATEGORY:",
        ]
        for cat, tests in report["by_category"].items():
            lines.append(f"  {cat}:")
            for t in tests:
                lines.append(f"    - {t}")

        lines.extend(["", "DETAILED ANALYSES:", ""])
        for a in report["analyses"]:
            lines.append(f"TEST: {a.get('test_name', '?')}")
            lines.append(f"  Root cause : {a.get('root_cause', '?')}")
            lines.append(f"  Category   : {a.get('cause_category', '?')}")
            lines.append(f"  Confidence : {a.get('confidence', '?')}")
            fix = a.get("fix", {})
            if fix.get("description"):
                lines.append(f"  Fix        : {fix['description']}")
                lines.append(f"  In file    : {fix.get('file', '?')}")
            lines.append("")

        self.save_text("\n".join(lines), "failure_analysis_report.txt")

    # ─────────────────────────────────────────────────────────────
    # FILE RESOLUTION
    # ─────────────────────────────────────────────────────────────

    def _resolve_test_file(self, test_file: str) -> Optional[Path]:
        """Find the actual path of a test file from various name formats."""
        candidates = [
            BASE_DIR / test_file,
            BASE_DIR / "tests" / test_file,
            BASE_DIR / "tests" / "generated" / test_file,
            Path(test_file),
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return None

    def _guess_test_file(self, test_name: str) -> str:
        """
        Guess which test file a test name comes from.
        Uses naming conventions from the test suites.
        """
        name_lower = test_name.lower()
        if "flow" in name_lower or "nova" in name_lower:
            return "tests/nova_flows.py"
        elif "hardware" in name_lower:
            return "tests/hardware_sanity.py"
        elif "payment" in name_lower or "transaction" in name_lower:
            return "tests/transaction_tests.py"
        else:
            return "tests/ui_sanity.py"
