"""
platform.py — NayaxQAPlatform: The Orchestrator
=================================================
This is the top-level class that ties all 4 agents together into a single
cohesive pipeline. Think of it as the "project manager" — it decides which
agents to run, in what order, and passes information between them.

THE 4-AGENT PIPELINE:
─────────────────────
  ┌─────────────────────────────────────────────────────────────────┐
  │                    NayaxQAPlatform                               │
  │                                                                  │
  │  [1] FlowExplorer  →  maps the app (run once or on-demand)      │
  │         ↓                                                        │
  │  [2] TestGenerator  →  generates tests from the map             │
  │         ↓                                                        │
  │  [3] QADecisionAgent  →  runs tests intelligently               │
  │         ↓                                                        │
  │  [4] FailureAnalyst  →  diagnoses any failures                  │
  └─────────────────────────────────────────────────────────────────┘

MODES OF OPERATION:
────────────────────
  full_pipeline()     — Run all 4 agents end-to-end (recommended)
  explore_only()      — Just map the app (Agent 1)
  generate_only()     — Just generate tests (Agent 2)
  run_only()          — Just run tests (Agent 3)
  analyze_only()      — Just analyze failures (Agent 4)
  smart_run()         — Run + analyze failures automatically

USAGE:
──────
  from agents import NayaxQAPlatform
  platform = NayaxQAPlatform(device_serial="af8e6020")
  platform.full_pipeline()
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from .base_agent    import BaseAgent, BASE_DIR, MODEL_SMART, MODEL_FAST
from .flow_explorer import FlowExplorerAgent
from .test_generator import TestGeneratorAgent
from .qa_decision   import QADecisionAgent
from .failure_analyst import FailureAnalystAgent


# ─────────────────────────────────────────────────────────────────────────────
# PLATFORM CLASS
# ─────────────────────────────────────────────────────────────────────────────

class NayaxQAPlatform:
    """
    The orchestrating platform that ties all 4 agents into a single pipeline.

    This class is your main entry point for everything. Whether you want to
    run the full pipeline or just one specific agent, this is where you start.

    EXAMPLE — Full pipeline (recommended for daily QA):
    ────────────────────────────────────────────────────
        platform = NayaxQAPlatform(device_serial="af8e6020")
        report = platform.full_pipeline()
        print(f"Tests: {report['passed']}/{report['total']} passed")

    EXAMPLE — Smart run (test + auto-diagnose failures):
    ──────────────────────────────────────────────────────
        report = platform.smart_run(suites=["hardware_sanity", "ui_sanity"])

    EXAMPLE — Just explore the app:
    ─────────────────────────────────
        platform.explore_only()
        # Result saved to agent_output/app_map.json

    EXAMPLE — Generate tests for a specific flow:
    ────────────────────────────────────────────────
        platform.generate_only(flows=["purchase_flow", "refund_flow"])
    """

    def __init__(self, device_serial: str = "af8e6020"):
        self.device_serial = device_serial
        self.session_start = datetime.now()

        # Output directory
        self.output_dir = BASE_DIR / "agent_output"
        self.output_dir.mkdir(exist_ok=True)

        # Lazy-loaded agents (only created when needed)
        self._explorer:  Optional[FlowExplorerAgent]   = None
        self._generator: Optional[TestGeneratorAgent]  = None
        self._runner:    Optional[QADecisionAgent]      = None
        self._analyst:   Optional[FailureAnalystAgent]  = None

        # Pipeline state (results accumulate here)
        self.pipeline_state = {
            "session_id":    self.session_start.strftime("%Y%m%d_%H%M%S"),
            "device_serial": device_serial,
            "stages_run":    [],
            "total_cost":    0.0,
            "errors":        [],
        }

        print("=" * 65)
        print("  NAYAX QA PLATFORM  —  v1.0")
        print("=" * 65)
        print(f"  Device   : {device_serial}")
        print(f"  Session  : {self.pipeline_state['session_id']}")
        print(f"  Output   : {self.output_dir}")
        print("=" * 65)
        print()

    # ─────────────────────────────────────────────────────────────
    # LAZY AGENT ACCESSORS
    # Agents are only instantiated when first accessed, so you don't
    # pay the initialization cost for agents you don't use.
    # ─────────────────────────────────────────────────────────────

    @property
    def explorer(self) -> FlowExplorerAgent:
        if self._explorer is None:
            print("  [Platform] Initializing FlowExplorer Agent...")
            self._explorer = FlowExplorerAgent(self.device_serial)
        return self._explorer

    @property
    def generator(self) -> TestGeneratorAgent:
        if self._generator is None:
            print("  [Platform] Initializing TestGenerator Agent...")
            self._generator = TestGeneratorAgent(self.device_serial)
        return self._generator

    @property
    def runner(self) -> QADecisionAgent:
        if self._runner is None:
            print("  [Platform] Initializing QADecision Agent...")
            self._runner = QADecisionAgent(self.device_serial)
        return self._runner

    @property
    def analyst(self) -> FailureAnalystAgent:
        if self._analyst is None:
            print("  [Platform] Initializing FailureAnalyst Agent...")
            self._analyst = FailureAnalystAgent(self.device_serial)
        return self._analyst

    # ─────────────────────────────────────────────────────────────
    # PIPELINE MODES
    # ─────────────────────────────────────────────────────────────

    def full_pipeline(
        self,
        explore:  bool = True,
        generate: bool = True,
        run:      bool = True,
        analyze:  bool = True,
        suites:   Optional[List[str]] = None,
        flows:    Optional[List[str]] = None,
    ) -> dict:
        """
        Run the complete 4-agent pipeline end-to-end.

        This is the "gold standard" run — it maps the app, generates tests,
        runs them intelligently, and diagnoses any failures. Recommended for
        weekly full-regression runs.

        Args:
            explore:  Run Agent 1 (FlowExplorer) to map the app
            generate: Run Agent 2 (TestGenerator) to create/update tests
            run:      Run Agent 3 (QADecisionAgent) to execute tests
            analyze:  Run Agent 4 (FailureAnalyst) to diagnose failures
            suites:   Limit which test suites to run (default: all)
            flows:    Limit which flows to generate tests for (default: all)

        Returns:
            Complete pipeline report dict with results from all stages.
        """
        self._section("FULL PIPELINE — Starting 4-Agent Run")

        # Stage 1: Map the app
        if explore:
            self._run_stage("EXPLORE", self._stage_explore)

        # Stage 2: Generate tests from the map
        if generate:
            self._run_stage("GENERATE", lambda: self._stage_generate(flows))

        # Stage 3: Run the tests intelligently
        run_summary = None
        if run:
            run_summary = self._run_stage("RUN", lambda: self._stage_run(suites))

        # Stage 4: Analyze failures
        if analyze and run_summary:
            failed_count = run_summary.get("failed", 0)
            if failed_count > 0:
                self._run_stage(
                    "ANALYZE",
                    lambda: self._stage_analyze(run_summary)
                )
            else:
                print("  [Platform] No failures to analyze — skipping Agent 4")
                self.pipeline_state["stages_run"].append({
                    "stage":  "ANALYZE",
                    "status": "skipped",
                    "reason": "No failures",
                })

        # Build and save final report
        final_report = self._build_final_report(run_summary)
        self._save_pipeline_report(final_report)
        self._print_final_summary(final_report)

        return final_report

    def smart_run(self, suites: Optional[List[str]] = None) -> dict:
        """
        Run tests + auto-analyze failures. Skips explore/generate.

        This is the "daily QA" mode — fast, focused, and smart.
        Use this when you already have a good app map and tests generated.

        Args:
            suites: List of suite names to run. None = run all.

        Returns:
            Run + analysis report.
        """
        self._section("SMART RUN — Tests + Auto-Analysis")
        return self.full_pipeline(
            explore=False,
            generate=False,
            run=True,
            analyze=True,
            suites=suites,
        )

    def explore_only(self) -> dict:
        """
        Run only Agent 1 (FlowExplorer).
        Maps every screen, button, and navigation path in the app.
        Output: agent_output/app_map.json
        """
        self._section("EXPLORE ONLY — Mapping the App")
        result = self._run_stage("EXPLORE", self._stage_explore)
        return result or {}

    def generate_only(self, flows: Optional[List[str]] = None) -> dict:
        """
        Run only Agent 2 (TestGenerator).
        Generates Python test files for each flow.
        Output: tests/generated/test_{flow_id}.py

        Args:
            flows: List of flow IDs to generate. None = generate all.
        """
        self._section("GENERATE ONLY — Creating Test Files")
        result = self._run_stage("GENERATE", lambda: self._stage_generate(flows))
        return result or {}

    def run_only(self, suites: Optional[List[str]] = None) -> dict:
        """
        Run only Agent 3 (QADecisionAgent).
        Runs test suites with AI-driven ordering decisions.
        Output: agent_output/last_run_report.json

        Args:
            suites: List of suite names to run. None = run all.
        """
        self._section("RUN ONLY — Executing Tests")
        result = self._run_stage("RUN", lambda: self._stage_run(suites))
        return result or {}

    def analyze_only(self, test_name: Optional[str] = None) -> dict:
        """
        Run only Agent 4 (FailureAnalyst).
        Analyzes failures from the last test run report.
        Output: agent_output/failure_analysis_report.json

        Args:
            test_name: Analyze a specific test. None = analyze all failures.
        """
        self._section("ANALYZE ONLY — Diagnosing Failures")
        result = self._run_stage("ANALYZE", lambda: self._stage_analyze_standalone(test_name))
        return result or {}

    # ─────────────────────────────────────────────────────────────
    # STAGE IMPLEMENTATIONS
    # ─────────────────────────────────────────────────────────────

    def _stage_explore(self) -> dict:
        """Stage 1: Explore the app and build the map."""
        print("  [Stage 1] FlowExplorer: Mapping the Nayax POS app...")
        print("  This will take 3-5 minutes while Claude analyzes each screen.")
        print()

        app_map = self.explorer.explore()

        screen_count = len(app_map)
        total_elements = sum(
            len(v.get("buttons", [])) + len(v.get("inputs", []))
            for v in app_map.values()
            if isinstance(v, dict)
        )

        result = {
            "stage":          "explore",
            "screens_mapped": screen_count,
            "elements_found": total_elements,
            "map_file":       str(self.output_dir / "app_map.json"),
        }

        print(f"\n  ✓ Exploration complete: {screen_count} screens, {total_elements} elements")
        return result

    def _stage_generate(self, flows: Optional[List[str]] = None) -> dict:
        """Stage 2: Generate test files from the app map."""
        print("  [Stage 2] TestGenerator: Writing test code...")
        print()

        if flows:
            results = {}
            for flow_id in flows:
                result = self.generator.generate_for_flow(flow_id)
                if result:
                    results[flow_id] = result
        else:
            results = self.generator.generate_all()

        generated_count = len(results)
        result = {
            "stage":           "generate",
            "flows_generated": generated_count,
            "flows":           list(results.keys()),
            "output_dir":      str(BASE_DIR / "tests" / "generated"),
        }

        print(f"\n  ✓ Generation complete: {generated_count} test files written")
        return result

    def _stage_run(self, suites: Optional[List[str]] = None) -> dict:
        """Stage 3: Run the test suites with AI-driven decisions."""
        print("  [Stage 3] QADecisionAgent: Running tests...")
        print()

        summary = self.runner.run_full_suite(suites=suites)

        # Track cost
        if hasattr(self.runner, 'total_cost'):
            self.pipeline_state["total_cost"] += self.runner.total_cost

        print(f"\n  ✓ Tests complete: {summary.get('passed', 0)}/{summary.get('total', 0)} passed")
        return summary

    def _stage_analyze(self, run_summary: dict) -> dict:
        """Stage 4: Analyze failures from a completed run."""
        print("  [Stage 4] FailureAnalyst: Diagnosing failures...")
        failed_tests = run_summary.get("failed_tests", [])
        print(f"  Analyzing {len(failed_tests)} failures...")
        print()

        report = self.analyst.analyze_last_run_failures()

        # Track cost
        if hasattr(self.analyst, 'total_cost'):
            self.pipeline_state["total_cost"] += self.analyst.total_cost

        analyses = report.get("analyses", [])
        print(f"\n  ✓ Analysis complete: {len(analyses)} failures diagnosed")
        return report

    def _stage_analyze_standalone(self, test_name: Optional[str] = None) -> dict:
        """Standalone analysis — loads last run report and analyzes."""
        if test_name:
            print(f"  [Stage 4] Analyzing failure: {test_name}")
            result = self.analyst.analyze_failure(test_name, error_message="", test_file=None)
            return {"analyses": [result]}
        else:
            return self._stage_analyze(run_summary={})

    # ─────────────────────────────────────────────────────────────
    # PIPELINE HELPERS
    # ─────────────────────────────────────────────────────────────

    def _run_stage(self, stage_name: str, stage_fn) -> Optional[dict]:
        """
        Run a pipeline stage with error handling and timing.

        Args:
            stage_name: Display name for the stage
            stage_fn:   The function to run

        Returns:
            Stage result dict, or None if it failed.
        """
        self._section(f"Stage: {stage_name}")
        start = time.time()

        try:
            result = stage_fn()
            elapsed = time.time() - start

            self.pipeline_state["stages_run"].append({
                "stage":   stage_name,
                "status":  "success",
                "elapsed": f"{elapsed:.1f}s",
            })

            print(f"\n  [{stage_name}] Completed in {elapsed:.1f}s")
            return result

        except Exception as e:
            elapsed = time.time() - start
            error_msg = f"{stage_name} failed: {str(e)}"

            print(f"\n  [{stage_name}] ERROR: {e}")

            self.pipeline_state["stages_run"].append({
                "stage":   stage_name,
                "status":  "error",
                "error":   str(e),
                "elapsed": f"{elapsed:.1f}s",
            })
            self.pipeline_state["errors"].append(error_msg)
            return None

    def _build_final_report(self, run_summary: Optional[dict]) -> dict:
        """Assemble the complete pipeline report."""
        session_elapsed = (datetime.now() - self.session_start).total_seconds()

        report = {
            "session_id":       self.pipeline_state["session_id"],
            "device_serial":    self.device_serial,
            "session_duration": f"{session_elapsed:.0f}s",
            "stages_run":       self.pipeline_state["stages_run"],
            "estimated_cost":   f"${self.pipeline_state['total_cost']:.4f}",
            "errors":           self.pipeline_state["errors"],
        }

        # Include test results if available
        if run_summary:
            report["test_results"] = {
                "total":     run_summary.get("total", 0),
                "passed":    run_summary.get("passed", 0),
                "failed":    run_summary.get("failed", 0),
                "pass_rate": run_summary.get("pass_rate", "0%"),
                "skipped":   run_summary.get("skipped", []),
            }

        return report

    def _save_pipeline_report(self, report: dict):
        """Save the pipeline report to agent_output/."""
        # JSON version
        report_path = self.output_dir / "pipeline_report.json"
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        # Human-readable version
        lines = [
            "NAYAX QA PLATFORM — PIPELINE REPORT",
            "=" * 60,
            f"Session   : {report['session_id']}",
            f"Device    : {report['device_serial']}",
            f"Duration  : {report['session_duration']}",
            f"Cost      : {report['estimated_cost']}",
            "",
            "STAGES:",
        ]
        for stage in report["stages_run"]:
            status_icon = "✓" if stage["status"] == "success" else "✗" if stage["status"] == "error" else "—"
            lines.append(f"  {status_icon} {stage['stage']:<12} {stage.get('elapsed', '')} ({stage['status']})")
            if stage.get("error"):
                lines.append(f"      Error: {stage['error']}")

        if "test_results" in report:
            tr = report["test_results"]
            lines.extend([
                "",
                "TEST RESULTS:",
                f"  Total   : {tr['total']}",
                f"  Passed  : {tr['passed']}",
                f"  Failed  : {tr['failed']}",
                f"  Rate    : {tr['pass_rate']}",
            ])
            if tr.get("skipped"):
                lines.append(f"  Skipped : {', '.join(tr['skipped'])}")

        if report.get("errors"):
            lines.extend(["", "ERRORS:"])
            for err in report["errors"]:
                lines.append(f"  ✗ {err}")

        txt_path = self.output_dir / "pipeline_report.txt"
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        print(f"\n  Report saved: {report_path}")

    def _print_final_summary(self, report: dict):
        """Print a clean final summary to the console."""
        print()
        print("=" * 65)
        print("  PIPELINE COMPLETE")
        print("=" * 65)

        if "test_results" in report:
            tr = report["test_results"]
            print(f"  Tests     : {tr['passed']}/{tr['total']} passed ({tr['pass_rate']})")

        stages_ok    = sum(1 for s in report["stages_run"] if s["status"] == "success")
        stages_total = len(report["stages_run"])
        print(f"  Stages    : {stages_ok}/{stages_total} completed")
        print(f"  Duration  : {report['session_duration']}")
        print(f"  Cost      : {report['estimated_cost']}")

        if report.get("errors"):
            print(f"  Errors    : {len(report['errors'])}")

        print()
        print(f"  Full report: agent_output/pipeline_report.txt")
        print("=" * 65)
        print()

    # ─────────────────────────────────────────────────────────────
    # UTILITY / CONVENIENCE METHODS
    # ─────────────────────────────────────────────────────────────

    def _section(self, title: str):
        """Print a visual section divider."""
        print()
        print("─" * 65)
        print(f"  {title}")
        print("─" * 65)

    def get_app_map(self) -> dict:
        """Load and return the saved app map (if it exists)."""
        map_file = self.output_dir / "app_map.json"
        if map_file.exists():
            with open(map_file) as f:
                return json.load(f)
        print("  [Platform] No app map found — run explore_only() first.")
        return {}

    def get_last_run_report(self) -> dict:
        """Load and return the last test run report (if it exists)."""
        report_file = self.output_dir / "last_run_report.json"
        if report_file.exists():
            with open(report_file) as f:
                return json.load(f)
        print("  [Platform] No run report found — run run_only() first.")
        return {}

    def get_failure_analysis(self) -> dict:
        """Load and return the last failure analysis (if it exists)."""
        analysis_file = self.output_dir / "failure_analysis_report.json"
        if analysis_file.exists():
            with open(analysis_file) as f:
                return json.load(f)
        print("  [Platform] No analysis found — run analyze_only() first.")
        return {}

    def status(self):
        """Print the current platform status (what's been done, what hasn't)."""
        print()
        print("PLATFORM STATUS")
        print("=" * 40)

        files_to_check = {
            "App Map":          self.output_dir / "app_map.json",
            "Last Run Report":  self.output_dir / "last_run_report.json",
            "Failure Analysis": self.output_dir / "failure_analysis_report.json",
            "Pipeline Report":  self.output_dir / "pipeline_report.json",
        }

        for name, path in files_to_check.items():
            if path.exists():
                mtime = datetime.fromtimestamp(path.stat().st_mtime)
                age = datetime.now() - mtime
                age_str = f"{int(age.total_seconds() / 60)}m ago" if age.total_seconds() < 3600 else f"{int(age.total_seconds() / 3600)}h ago"
                print(f"  ✓ {name:<20} (last updated: {age_str})")
            else:
                print(f"  ✗ {name:<20} (not found)")

        # Check generated tests
        gen_dir = BASE_DIR / "tests" / "generated"
        if gen_dir.exists():
            gen_files = list(gen_dir.glob("test_*.py"))
            print(f"  ✓ Generated Tests      ({len(gen_files)} files)")
        else:
            print("  ✗ Generated Tests       (directory not found)")

        print()
