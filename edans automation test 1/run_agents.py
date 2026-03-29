"""
run_agents.py — CLI Entry Point for the Nayax QA Agent Platform
================================================================
This is the file you run from the terminal (or the .bat shortcut).

USAGE:
------
  python run_agents.py                    # Run the full pipeline
  python run_agents.py --all              # Same as above
  python run_agents.py --explore          # Map the app only (Agent 1)
  python run_agents.py --generate         # Generate tests only (Agent 2)
  python run_agents.py --run              # Run tests only (Agent 3)
  python run_agents.py --analyze          # Analyze failures only (Agent 4)
  python run_agents.py --smart            # Run + auto-analyze (no explore/generate)
  python run_agents.py --status           # Show what files exist in agent_output/
  python run_agents.py --help             # Show this help

OPTIONS:
--------
  --device SERIAL   Specify device serial (default: af8e6020)
  --suites LIST     Comma-separated suites to run: hardware_sanity,ui_sanity
  --flows LIST      Comma-separated flows to generate: purchase_flow,refund_flow
  --dry-run         Preview what would happen without actually running

EXAMPLES:
---------
  # Daily QA run — tests + auto-diagnosis:
  python run_agents.py --smart

  # Full weekly regression:
  python run_agents.py --all

  # Run only hardware and UI tests:
  python run_agents.py --run --suites hardware_sanity,ui_sanity

  # Map the app (after a big UI update):
  python run_agents.py --explore

  # Generate new tests for specific flows:
  python run_agents.py --generate --flows purchase_flow,refund_flow

  # Check what the platform has done so far:
  python run_agents.py --status
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
import argparse
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(
        description="Nayax QA Agent Platform — Run AI-powered QA tests",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_agents.py                    Run the full 4-agent pipeline
  python run_agents.py --smart            Run tests + auto-analyze failures
  python run_agents.py --explore          Map the app (run after UI updates)
  python run_agents.py --run              Run tests with AI decisions
  python run_agents.py --status           Check what files are available
        """,
    )

    # Mode selection (mutually exclusive-ish — can combine some)
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--all",
        action="store_true",
        help="Run the full 4-agent pipeline (explore → generate → run → analyze)",
    )
    mode_group.add_argument(
        "--smart",
        action="store_true",
        help="Run tests + auto-analyze failures (skip explore/generate)",
    )
    mode_group.add_argument(
        "--explore",
        action="store_true",
        help="Agent 1: Map every screen, button, and menu in the app",
    )
    mode_group.add_argument(
        "--generate",
        action="store_true",
        help="Agent 2: Generate Python test files from the app map",
    )
    mode_group.add_argument(
        "--run",
        action="store_true",
        help="Agent 3: Run tests with AI-driven decisions",
    )
    mode_group.add_argument(
        "--analyze",
        action="store_true",
        help="Agent 4: Diagnose failures from the last run report",
    )
    mode_group.add_argument(
        "--status",
        action="store_true",
        help="Show platform status (which output files exist)",
    )

    # Options
    parser.add_argument(
        "--device",
        default="af8e6020",
        metavar="SERIAL",
        help="Android device serial (default: af8e6020)",
    )
    parser.add_argument(
        "--suites",
        default=None,
        metavar="LIST",
        help="Comma-separated test suites to run (e.g. hardware_sanity,ui_sanity)",
    )
    parser.add_argument(
        "--flows",
        default=None,
        metavar="LIST",
        help="Comma-separated flows to generate tests for",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without actually running anything",
    )
    parser.add_argument(
        "--test",
        default=None,
        metavar="TEST_NAME",
        help="Analyze a specific test failure by name (use with --analyze)",
    )

    return parser.parse_args()


def print_header():
    """Print a nice startup header."""
    print()
    print("=" * 64)
    print("         NAYAX QA AGENT PLATFORM  --  v1.0")
    print("         Powered by Claude AI (Anthropic)")
    print("=" * 64)
    print()


def check_environment():
    """Check that the environment is set up correctly."""
    import os

    issues = []

    # Check ANTHROPIC_API_KEY
    if not os.environ.get("ANTHROPIC_API_KEY"):
        issues.append(
            "ANTHROPIC_API_KEY is not set.\n"
            "  Set it with: set ANTHROPIC_API_KEY=your-key-here   (Windows CMD)\n"
            "              $env:ANTHROPIC_API_KEY='your-key-here'  (PowerShell)\n"
            "              export ANTHROPIC_API_KEY=your-key-here  (Bash)"
        )

    # Check required packages
    missing_packages = []
    for pkg in ["anthropic", "uiautomator2"]:
        try:
            __import__(pkg)
        except ImportError:
            missing_packages.append(pkg)

    if missing_packages:
        issues.append(
            f"Missing Python packages: {', '.join(missing_packages)}\n"
            f"  Install with: pip install {' '.join(missing_packages)}"
        )

    if issues:
        print("❌ Environment issues found:")
        for issue in issues:
            print(f"\n  {issue}")
        print()
        return False

    return True


def dry_run_preview(args):
    """Show what would happen in a dry run."""
    print("DRY RUN PREVIEW — Nothing will actually run")
    print("=" * 50)
    print()

    if args.explore or args.all:
        print("  [Agent 1 - FlowExplorer]")
        print("  - Connect to device and take screenshots")
        print("  - Ask Claude to identify all UI elements")
        print("  - Build app_map.json")
        print()

    if args.generate or args.all:
        print("  [Agent 2 - TestGenerator]")
        flows = args.flows.split(",") if args.flows else ["all flows"]
        print(f"  - Generate tests for: {', '.join(flows)}")
        print("  - Output: tests/generated/test_*.py")
        print()

    if args.run or args.smart or args.all:
        print("  [Agent 3 - QADecisionAgent]")
        suites = args.suites.split(",") if args.suites else ["all suites"]
        print(f"  - Run suites: {', '.join(suites)}")
        print("  - Claude decides order, skips, retries")
        print("  - Output: agent_output/last_run_report.json")
        print()

    if args.analyze or args.smart or args.all:
        print("  [Agent 4 - FailureAnalyst]")
        print("  - Load failures from last_run_report.json")
        print("  - Take screenshots + analyze with Claude vision")
        print("  - Output: agent_output/failure_analysis_report.json")
        print()

    print("Run without --dry-run to execute.")


def main():
    print_header()

    args = parse_args()

    # Environment check
    if not args.dry_run and not args.status:
        if not check_environment():
            sys.exit(1)

    # Dry run preview
    if args.dry_run:
        dry_run_preview(args)
        return

    # Parse lists
    suites = args.suites.split(",") if args.suites else None
    flows  = args.flows.split(",")  if args.flows  else None

    # Import platform (late import so env check can run first)
    try:
        from agents.platform import NayaxQAPlatform
    except ImportError as e:
        print(f"❌ Could not import agents: {e}")
        print("  Make sure you're running from the project directory.")
        sys.exit(1)

    # Status check (no device needed)
    if args.status:
        platform = NayaxQAPlatform.__new__(NayaxQAPlatform)
        platform.output_dir = Path(__file__).parent / "agent_output"
        platform.status()
        return

    # Create platform
    try:
        platform = NayaxQAPlatform(device_serial=args.device)
    except Exception as e:
        print(f"❌ Failed to initialize platform: {e}")
        sys.exit(1)

    # Run the selected mode
    try:
        if args.explore:
            platform.explore_only()

        elif args.generate:
            platform.generate_only(flows=flows)

        elif args.run:
            platform.run_only(suites=suites)

        elif args.analyze:
            platform.analyze_only(test_name=args.test)

        elif args.smart:
            platform.smart_run(suites=suites)

        else:
            # Default: full pipeline (same as --all)
            platform.full_pipeline(suites=suites, flows=flows)

    except KeyboardInterrupt:
        print("\n\n  Run interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Platform error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
