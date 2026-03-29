"""
qa_decision.py — Agent 3: The Manager
========================================
The QA Decision Agent is the brain of the test run. Instead of blindly running
all tests in a fixed order, it asks Claude after each batch: "given what just
happened, what should we do next?"

WHY BLIND TEST RUNNING IS A PROBLEM:
--------------------------------------
Imagine 75 tests. If test #3 (Open Trading Day) fails, then tests #10, #25,
and #40 (Purchase, Refund, Top-Up) will ALL also fail — because they all depend
on the trading day being open. You end up with 30+ "failures" that are actually
all caused by ONE root issue. The Decision Agent detects this and says:
"stop running purchase tests — they'll all fail until trading day is fixed."

WHAT CLAUDE DOES HERE:
-----------------------
Claude receives:
  - The full list of available test suites + test names
  - The results so far (what passed and what failed)
  - Any failure messages from the last batch
  - The current device state (what screen it's on)

Claude responds with:
  - run:    list of test suites to run next
  - skip:   list of tests to skip and why
  - retry:  list of tests to retry
  - stop:   whether to stop the run entirely
  - reason: explanation of the decision

HOW IT WORKS:
--------------
  1. Decision Agent calls Claude: "what should we run first?"
  2. Claude says: run hardware sanity first, then UI sanity
  3. Agent runs those tests, collects results
  4. Agent calls Claude again: "hardware passed, UI has 2 failures — what now?"
  5. Claude says: skip all transaction tests (they depend on UI), run nova flows instead
  6. And so on until the run is complete or Claude says stop

USAGE:
------
  from agents import QADecisionAgent
  agent = QADecisionAgent(device_serial="af8e6020")
  summary = agent.run_full_suite()
"""

import time
import json
import importlib
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

import uiautomator2 as u2

from .base_agent import BaseAgent, MODEL_FAST, BASE_DIR

# ─────────────────────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────────────────────

DECISION_SYSTEM = """
You are an expert QA orchestrator for the Nayax Nova 55F POS Android device.
Your job is to make intelligent decisions about which tests to run, skip, or retry
based on the current test results and device state.

You always respond with valid JSON only. No explanation before or after.

Response structure:
{
  "decision": "continue | stop | pause",
  "run_next": ["suite_name_1", "suite_name_2"],
  "skip": [
    {"suite": "suite_name", "tests": ["test1", "test2"], "reason": "why to skip"}
  ],
  "retry": ["suite_name_1"],
  "priority_message": "one sentence about the most important thing right now",
  "root_cause_hypothesis": "if there are failures, what might the root cause be",
  "recommendations": ["actionable recommendation 1", "actionable recommendation 2"]
}

DECISION RULES you must follow:
1. If Trading Day is closed (btn_open_cashier visible), purchase/refund/topup tests WILL fail
2. If the app crashes (no ecr:id/Phone.ItemsGrid visible), stop and restart
3. Hardware sanity always runs first — skip everything else if hardware fails critically
4. UI sanity runs before transaction tests — if basic UI is broken, transactions won't work
5. Nova flow tests are the highest value — prioritize them when environment is stable
6. If the same test has failed 3+ times, skip it and note it as a known issue
7. If >50% of tests are failing, stop the run and report — something is fundamentally wrong

AVAILABLE SUITES (in recommended order):
- hardware_sanity     (device hardware checks — run first)
- ui_sanity           (basic UI navigation — run second)
- transaction_tests   (payment flows — run third, requires open trading day)
- nova_flows          (all 17 tutorial flows — run fourth, most comprehensive)
- generated           (AI-generated tests for specific flows — run last)
"""


class QADecisionAgent(BaseAgent):
    """
    Agent 3: Intelligently orchestrates the test suite run.

    Attributes:
        all_results:    All test results accumulated during the run
        failure_counts: How many times each test has failed (for skip decisions)
        run_history:    Log of all decisions made during this run
    """

    # Available test suites mapped to their module paths
    AVAILABLE_SUITES = {
        "hardware_sanity":   "tests.hardware_sanity",
        "ui_sanity":         "tests.ui_sanity",
        "transaction_tests": "tests.transaction_tests",
        "nova_flows":        "tests.nova_flows",
        # AI-generated suites (from TestGeneratorAgent + Nova 55F guide)
        "gen_trading_day":        "tests.generated.test_trading_day",
        "gen_purchase":           "tests.generated.test_purchase",
        "gen_refund":             "tests.generated.test_refund",
        "gen_top_up":             "tests.generated.test_top_up",
        "gen_attendance":         "tests.generated.test_attendance",
        "gen_calculator_extras":  "tests.generated.test_calculator_extras",
        "gen_assign_customer":    "tests.generated.test_assign_customer",
        "gen_card_id":            "tests.generated.test_card_identification",
        "gen_sms":                "tests.generated.test_sms_notifications",
        "gen_catalog_mgmt":       "tests.generated.test_catalog_management",
        "gen_reports":            "tests.generated.test_reports",
    }

    def __init__(self, device_serial: str = "af8e6020"):
        super().__init__("QADecisionAgent", device_serial)
        self.all_results    = []
        self.failure_counts = {}   # test_name → count of failures
        self.run_history    = []   # list of decision dicts
        self.skipped_suites = set()

    # ─────────────────────────────────────────────────────────────
    # MAIN ENTRY POINT
    # ─────────────────────────────────────────────────────────────

    def run_full_suite(self, suites: Optional[List[str]] = None) -> dict:
        """
        Run the complete QA suite with AI-driven decisions.

        Args:
            suites: List of suite names to include. If None, runs all available.

        Returns:
            Summary dict with all results, decisions, and recommendations.
        """
        available = suites or list(self.AVAILABLE_SUITES.keys())

        self.section("QA DECISION AGENT — Starting Intelligent Test Run")
        self.log.info(f"  Available suites: {available}")

        # Get initial decision from Claude
        decision = self._ask_claude_decision(
            suites_remaining=available,
            results_so_far=[],
            message="Starting fresh test run. What should we run first and why?",
        )
        self.run_history.append(decision)
        self._log_decision(decision)

        suites_remaining = [s for s in available if s not in self.skipped_suites]

        # Main decision loop
        while suites_remaining:
            # Run the suites Claude recommended
            run_next = decision.get("run_next", suites_remaining[:1])
            run_next = [s for s in run_next if s in suites_remaining]

            if not run_next:
                self.log.info("  Claude didn't specify next suite — running first available")
                run_next = suites_remaining[:1]

            # Execute each recommended suite
            for suite_name in run_next:
                if suite_name not in suites_remaining:
                    continue

                self.section(f"Running suite: {suite_name}")
                results = self._run_suite(suite_name)
                self.all_results.extend(results)
                suites_remaining.remove(suite_name)

                # Update failure counts
                for r in results:
                    if r[0] == "FAIL":
                        name = r[1]
                        self.failure_counts[name] = self.failure_counts.get(name, 0) + 1

            # If no more suites, we're done
            if not suites_remaining:
                break

            # Ask Claude what to do next
            decision = self._ask_claude_decision(
                suites_remaining=suites_remaining,
                results_so_far=self.all_results,
                message=f"Just ran: {run_next}. {len(suites_remaining)} suites remaining.",
            )
            self.run_history.append(decision)
            self._log_decision(decision)

            # Handle skips
            for skip_item in decision.get("skip", []):
                suite = skip_item.get("suite")
                reason = skip_item.get("reason", "Claude decided to skip")
                if suite in suites_remaining:
                    self.log.info(f"  SKIP: {suite} — {reason}")
                    suites_remaining.remove(suite)
                    self.skipped_suites.add(suite)

            # Handle retry (add back to front of queue)
            for retry_suite in decision.get("retry", []):
                if retry_suite not in suites_remaining:
                    suites_remaining.insert(0, retry_suite)
                    self.log.info(f"  RETRY: {retry_suite}")

            # Check for stop decision
            if decision.get("decision") == "stop":
                self.log.warning("  Claude decided to STOP the run")
                self.log.warning(f"  Reason: {decision.get('priority_message', '')}")
                break

        # Generate final summary
        summary = self._build_summary(decision)
        self._save_run_report(summary)
        self.cost_summary()
        return summary

    # ─────────────────────────────────────────────────────────────
    # CLAUDE DECISION MAKING
    # ─────────────────────────────────────────────────────────────

    def _ask_claude_decision(
        self,
        suites_remaining: List[str],
        results_so_far: List[tuple],
        message: str = "",
    ) -> dict:
        """
        Ask Claude to make a decision about what to run next.

        Args:
            suites_remaining: Suites not yet run
            results_so_far:   All results collected so far
            message:          Context message about the current situation

        Returns:
            Decision dict from Claude.
        """
        # Build results summary (don't send full list — too many tokens)
        passed = [r for r in results_so_far if r[0] == "PASS"]
        failed = [r for r in results_so_far if r[0] == "FAIL"]

        # Get recent failures (last 10) with their error messages
        recent_failures = []
        for r in failed[-10:]:
            recent_failures.append({
                "test":   r[1],
                "reason": r[2] if len(r) > 2 else "unknown",
                "times_failed": self.failure_counts.get(r[1], 1),
            })

        # Get current device state
        device_state = self._get_device_state()

        prompt = f"""
{message}

CURRENT STATE:
- Suites remaining : {suites_remaining}
- Tests passed     : {len(passed)}
- Tests failed     : {len(failed)}
- Skipped suites   : {list(self.skipped_suites)}
- Device state     : {json.dumps(device_state, indent=2)}

RECENT FAILURES (last {len(recent_failures)}):
{json.dumps(recent_failures, indent=2)}

FAILURE COUNTS (tests that failed multiple times):
{json.dumps({k: v for k, v in self.failure_counts.items() if v > 1}, indent=2)}

Based on this information, what should we do next?
Remember: respond with only valid JSON using the specified structure.
"""

        raw = self.ask(
            prompt=prompt,
            system=DECISION_SYSTEM,
            model=MODEL_FAST,
            use_thinking=True,   # Thinking helps Claude reason about test dependencies
            max_tokens=2048,
        )

        return self._parse_decision(raw)

    def _get_device_state(self) -> dict:
        """
        Capture the current state of the device.
        This tells Claude if the device is ready, stuck, or showing an error.
        """
        try:
            device = self.device
            state = {
                "main_screen_visible": device(resourceId="ecr:id/Phone.ItemsGrid").exists(),
                "close_screen_visible": device(resourceId="com.nayax.pos:id/btn_open_cashier").exists(),
                "dialog_visible": any(
                    device(text=t).exists()
                    for t in ["OK", "Close", "Cancel", "לא"]
                ),
            }
            # Try to get current focused app
            app_info = self.current_app_info()
            state["current_package"] = app_info.get("package", "unknown")
            return state
        except Exception as e:
            return {"error": str(e)}

    def _parse_decision(self, raw: str) -> dict:
        """Parse Claude's JSON decision response."""
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            self.log.warning("  Decision JSON parse failed — using default decision")
            return {
                "decision":             "continue",
                "run_next":             [],
                "skip":                 [],
                "retry":                [],
                "priority_message":     "Parse failed — continuing with default order",
                "root_cause_hypothesis":"",
                "recommendations":      [],
            }

    # ─────────────────────────────────────────────────────────────
    # TEST EXECUTION
    # ─────────────────────────────────────────────────────────────

    def _run_suite(self, suite_name: str) -> List[tuple]:
        """
        Import and run one test suite.

        HOW TEST MODULES WORK:
        ----------------------
        Each test file (hardware_sanity.py, ui_sanity.py, etc.) has a
        run(device, log) function that:
          - Runs all tests in that file
          - Returns a list of result tuples: [("PASS", "test name"), ...]
            or [("FAIL", "test name", "error message"), ...]

        We import the module dynamically using importlib so we can run
        any suite by name without hardcoding the imports.

        Args:
            suite_name: Name from AVAILABLE_SUITES dict

        Returns:
            List of result tuples from the suite.
        """
        module_path = self.AVAILABLE_SUITES.get(suite_name)
        if not module_path:
            self.log.warning(f"  Unknown suite: {suite_name}")
            return []

        try:
            # Add project root to Python path so imports work
            project_root = str(BASE_DIR)
            if project_root not in sys.path:
                sys.path.insert(0, project_root)

            # Import the test module
            module = importlib.import_module(module_path)

            # Reload it to pick up any changes made during this session
            importlib.reload(module)

            self.log.info(f"  Running {suite_name}...")
            start_time = time.time()

            # Call the suite's run() function
            results = module.run(self.device, self.log.info)

            elapsed = time.time() - start_time
            passed  = sum(1 for r in results if r[0] == "PASS")
            failed  = sum(1 for r in results if r[0] == "FAIL")

            self.log.info(
                f"  {suite_name} complete: "
                f"{passed} passed, {failed} failed "
                f"({elapsed:.1f}s)"
            )

            return results or []

        except ImportError as e:
            self.log.error(f"  Could not import suite '{suite_name}': {e}")
            return [("FAIL", f"{suite_name} (import error)", str(e))]
        except Exception as e:
            self.log.error(f"  Suite '{suite_name}' crashed: {e}")
            return [("FAIL", f"{suite_name} (crashed)", str(e))]

    # ─────────────────────────────────────────────────────────────
    # REPORTING
    # ─────────────────────────────────────────────────────────────

    def _log_decision(self, decision: dict):
        """Print the Claude decision to the log in a readable format."""
        self.log.info(f"\n  Claude's Decision:")
        self.log.info(f"  Action  : {decision.get('decision', '?')}")
        self.log.info(f"  Run next: {decision.get('run_next', [])}")
        self.log.info(f"  Priority: {decision.get('priority_message', '')}")
        if decision.get("root_cause_hypothesis"):
            self.log.info(f"  Root cause hypothesis: {decision.get('root_cause_hypothesis')}")
        for rec in decision.get("recommendations", []):
            self.log.info(f"  → {rec}")
        self.log.info("")

    def _build_summary(self, last_decision: dict) -> dict:
        """Build the final run summary dict."""
        passed = [r for r in self.all_results if r[0] == "PASS"]
        failed = [r for r in self.all_results if r[0] == "FAIL"]

        return {
            "total":        len(self.all_results),
            "passed":       len(passed),
            "failed":       len(failed),
            "pass_rate":    f"{100*len(passed)/max(len(self.all_results),1):.1f}%",
            "skipped":      list(self.skipped_suites),
            "all_results":  self.all_results,
            "failed_tests": [(r[1], r[2] if len(r) > 2 else "") for r in failed],
            "decisions_made": len(self.run_history),
            "recommendations": last_decision.get("recommendations", []),
        }

    def _save_run_report(self, summary: dict):
        """Save the complete run report to agent_output/."""
        self.save_json(summary, "last_run_report.json")

        # Human-readable version
        lines = [
            "QA RUN REPORT",
            "=" * 60,
            f"Total tests  : {summary['total']}",
            f"Passed       : {summary['passed']}",
            f"Failed       : {summary['failed']}",
            f"Pass rate    : {summary['pass_rate']}",
            f"Skipped      : {summary['skipped']}",
            f"Decisions    : {summary['decisions_made']}",
            "",
            "FAILED TESTS:",
        ]
        for name, reason in summary["failed_tests"]:
            lines.append(f"  ✘ {name}")
            if reason:
                lines.append(f"    {str(reason)[:100]}")

        if summary["recommendations"]:
            lines.append("")
            lines.append("CLAUDE'S RECOMMENDATIONS:")
            for rec in summary["recommendations"]:
                lines.append(f"  → {rec}")

        self.save_text("\n".join(lines), "last_run_report.txt")

        # Print summary to console
        self.section("RUN COMPLETE")
        self.log.info(f"  {summary['passed']}/{summary['total']} passed ({summary['pass_rate']})")
        if summary["failed_tests"]:
            self.log.info(f"\n  Failed tests ({len(summary['failed_tests'])}):")
            for name, _ in summary["failed_tests"][:10]:
                self.log.info(f"    ✘ {name}")
