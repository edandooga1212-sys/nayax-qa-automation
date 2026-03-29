"""
run_agent.py — QA Test Agent CLI
=================================
Reads a Jira ticket (from Jira API, a text file, or interactive paste)
and outputs a ready-to-run pytest file.

Usage examples
--------------
  # Interactive — paste ticket text at the prompt
  python run_agent.py

  # From a saved text file
  python run_agent.py --id ECR-123 --file ticket.txt

  # Inline body
  python run_agent.py --id ECR-123 --summary "Cart shows wrong total" --body "Steps:..."

  # Fetch directly from Jira (requires JIRA_URL, JIRA_EMAIL, JIRA_TOKEN env vars)
  python run_agent.py --jira ECR-123
"""

import argparse
import os
import sys

from agent.ticket_parser import parse_ticket
from agent.test_generator import generate_test

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "tests", "generated")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _interactive() -> tuple[str, str, str]:
    print("\n=== QA Test Agent — Interactive Mode ===\n")
    ticket_id = input("Ticket ID (e.g. ECR-123): ").strip()
    summary   = input("Summary / title         : ").strip()
    print("\nPaste the full ticket body below.")
    print("Type END on a new line when done.\n")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip().upper() == "END":
            break
        lines.append(line)
    return ticket_id, summary, "\n".join(lines)


def _from_jira(ticket_id: str) -> tuple[str, str, str]:
    from agent.jira_client import JiraClient
    client = JiraClient()
    print(f"[Jira] Fetching {ticket_id}...")
    data = client.get_ticket(ticket_id)
    print(f"[Jira] '{data['summary']}' ({data['status']})")
    return data["id"], data["summary"], data["description"]


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a pytest UI test from a Jira ticket",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--jira",    metavar="ID",   help="Fetch ticket from Jira API")
    parser.add_argument("--id",      metavar="ID",   help="Ticket ID (used with --file or --body)")
    parser.add_argument("--summary", metavar="TEXT", help="One-line ticket summary")
    parser.add_argument("--body",    metavar="TEXT", help="Full ticket body text")
    parser.add_argument("--file",    metavar="PATH", help="Path to text file with ticket body")
    parser.add_argument("--out",     metavar="DIR",  help=f"Output directory (default: {OUTPUT_DIR})")
    args = parser.parse_args()

    out_dir = args.out or OUTPUT_DIR

    # ── Resolve ticket source ─────────────────────────────────────────────
    if args.jira:
        ticket_id, summary, body = _from_jira(args.jira)

    elif args.id:
        ticket_id = args.id
        summary   = args.summary or args.id
        if args.file:
            with open(args.file, encoding="utf-8") as f:
                body = f.read()
        else:
            body = args.body or ""

    else:
        ticket_id, summary, body = _interactive()

    if not body.strip():
        print("[Agent] No ticket body provided — nothing to parse.", file=sys.stderr)
        sys.exit(1)

    # ── Parse & generate ──────────────────────────────────────────────────
    ticket   = parse_ticket(ticket_id, summary, body)
    out_path = generate_test(ticket, out_dir)

    print(f"\n[Agent] Ticket   : {ticket_id} — {summary}")
    print(f"[Agent] Steps    : {len(ticket.steps)} step(s) parsed")
    print(f"[Agent] Test file: {out_path}")
    print(f"\nRun it with:\n  pytest \"{out_path}\" -v\n")


if __name__ == "__main__":
    main()
