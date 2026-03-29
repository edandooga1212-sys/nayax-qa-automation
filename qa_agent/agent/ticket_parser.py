"""
ticket_parser.py
Converts raw Jira ticket text into a structured ParsedTicket with typed Steps.
The parser understands common QA ticket formats:
  - Numbered steps  : "1. Tap the menu button"
  - Labelled steps  : "Step 1: Open the catalog"
  - Mixed prose     : falls back to sentence splitting
"""
import re
from dataclasses import dataclass, field
from typing import List


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class Step:
    number: int
    action: str   # normalised verb: tap | navigate | enter | assert | scroll | wait
    target: str   # what the action is performed on
    value:  str = ""   # optional input value (for enter/type steps)
    raw:    str = ""   # original step text, kept for comments in generated code


@dataclass
class ParsedTicket:
    ticket_id: str
    summary:   str
    steps:     List[Step] = field(default_factory=list)
    expected:  str = ""
    actual:    str = ""
    preconditions: str = ""


# ── Action normalisation ──────────────────────────────────────────────────────

# Order matters — more specific patterns before generic ones
_ACTION_PATTERNS = [
    (r'\b(navigate to|go to|open|launch|visit|land on)\b',  'navigate'),
    (r'\b(scroll|swipe)\b',                                  'scroll'),
    (r'\b(enter|type|input|fill in|fill|write|set)\b',       'enter'),
    (r'\b(verify|check|assert|confirm|ensure|validate|'
     r'see|observe|notice|expect|should)\b',                 'assert'),
    (r'\b(wait for|wait)\b',                                 'wait'),
    (r'\b(tap|click|press|select|choose|hit|touch)\b',       'tap'),
]


def _normalise_action(text: str):
    """Return (action_verb, cleaned_target) from a raw step string."""
    for pattern, verb in _ACTION_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            # Remove the matched verb from the target string
            target = (text[: m.start()] + text[m.end() :]).strip(" -–—:")
            return verb, target or text.strip()
    # Default — treat entire text as a tap target
    return 'tap', text.strip()


# ── Section extraction ────────────────────────────────────────────────────────

def _extract_section(body: str, *headers: str) -> str:
    """
    Pull out a block of text under any of the given header names.
    Stops at the next header-looking line or end of string.
    """
    for header in headers:
        pattern = (
            rf'(?im)^{re.escape(header)}\s*[:\n]'
            rf'(.*?)'
            rf'(?=\n[A-Z][^\n]{{2,}}[:\n]|\Z)'
        )
        m = re.search(pattern, body, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""


# ── Step parsing ──────────────────────────────────────────────────────────────

_STEP_LINE = re.compile(
    r'^(?:step\s*)?(\d+)\s*[.):\-]\s*(.+)',
    re.IGNORECASE,
)


def _parse_steps(text: str) -> List[Step]:
    steps: List[Step] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _STEP_LINE.match(line)
        if m:
            number   = int(m.group(1))
            raw_text = m.group(2).strip()
            action, target = _normalise_action(raw_text)

            # Extract value for enter/type steps  e.g. "Enter 'admin' in username field"
            value = ""
            if action == 'enter':
                val_m = re.search(r"['\"](.+?)['\"]", raw_text)
                if val_m:
                    value = val_m.group(1)

            steps.append(Step(
                number=number,
                action=action,
                target=target,
                value=value,
                raw=raw_text,
            ))
    return steps


# ── Public API ────────────────────────────────────────────────────────────────

def parse_ticket(ticket_id: str, summary: str, body: str) -> ParsedTicket:
    """
    Parse a raw Jira ticket body into a ParsedTicket.

    Args:
        ticket_id : e.g. "ECR-123"
        summary   : one-line ticket title
        body      : full ticket description text

    Returns:
        ParsedTicket with steps, expected result, actual result, preconditions.
    """
    ticket = ParsedTicket(ticket_id=ticket_id, summary=summary)

    ticket.preconditions = _extract_section(
        body, "Preconditions", "Prerequisites", "Pre-conditions", "Setup"
    )
    ticket.expected = _extract_section(
        body, "Expected Result", "Expected Behavior", "Expected", "Expected outcome"
    )
    ticket.actual = _extract_section(
        body, "Actual Result", "Actual Behavior", "Actual", "Current behavior"
    )

    # Try to find a dedicated steps section first
    steps_text = _extract_section(
        body, "Steps to Reproduce", "Steps", "Reproduction Steps",
        "How to Reproduce", "Test Steps", "Steps to test"
    )

    # Fall back to scanning the whole body if no dedicated section found
    source = steps_text if steps_text else body
    ticket.steps = _parse_steps(source)

    return ticket
