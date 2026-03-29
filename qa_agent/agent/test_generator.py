"""
test_generator.py
Converts a ParsedTicket into a ready-to-run pytest file.
Each step becomes a commented action line so the test reads
exactly like the original ticket.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import List

from agent.ticket_parser import ParsedTicket, Step
from agent.element_resolver import (
    resolve,
    SCREEN_INSTANCES,
    SCREEN_IMPORTS,
)


# ── resource_id → screen method call ─────────────────────────────────────────

_TAP_METHODS: dict[str, str] = {
    "ecr:id/Other.TopBarMenuBtn":                              "catalog.open_menu()",
    "ecr:id/CatalogScreen.Cart":                               "catalog.open_cart()",
    "ecr:id/CatalogScreen.Search":                             "catalog.tap_search()",
    "ecr:id/CategoryItem.ConstraintLayout":                    "catalog.tap_category()",
    "ecr:id/CatalogGridItem.Box":                              "catalog.tap_product()",
    "ecr:id/NayaxTabLayout.Column":                            "catalog.tap_tab()",
    "ecr:id/Other.MainButton":                                 "catalog.tap_main_button()",
    "ecr:id/TopBar.TopBar15":                                  "catalog.tap(CatalogScreen.MENU_BTN)",
    "ecr:id/NayaxDialog.NegativeBtn":                          "exit_dialog.cancel()",
    "ecr:id/NayaxDialog.PositiveBtn":                          "exit_dialog.confirm()",
    "ecr:id/QuantityDialogPhone.Image":                        "item_dialog.tap_plus()",
    "ecr:id/QuantityDialogPhone.Image1":                       "item_dialog.tap_minus()",
    "ecr:id/QuantityDialogPhone.Box1":                         "item_dialog.tap_next()",
    "ecr:id/QuantityDialogPhone.Box":                          "item_dialog.tap(ItemDialogScreen.QTY_BOX)",
    "ecr:id/Modifiers.DefaultModifierItemImpl_1":              "modifiers.select_modifier(0)",
    "ecr:id/Modifiers.DefaultModifierItemImplRadioButton_1":   "modifiers.select_radio(0)",
    "ecr:id/Modifiers.DefaultModifierItemImpl_2":              "modifiers.select_modifier(1)",
    "ecr:id/Modifiers.DefaultModifierItemImplRadioButton_2":   "modifiers.select_radio(1)",
    "ecr:id/ModifiersScreen.AddItemButton":                    "modifiers.tap_add_item()",
    "ecr:id/CloseButton.IconButton":                           "modifiers.close()",
    "com.android.systemui:id/back":                            "app.press('back')",
}

_ASSERT_METHODS: dict[str, str] = {
    "ecr:id/CatalogGridItem.Box":                "catalog.assert_on_catalog()",
    "ecr:id/CatalogScreen.Cart":                 "catalog.assert_cart_visible()",
    "ecr:id/NayaxDialog.PositiveBtn":            "exit_dialog.assert_dialog_visible()",
    "ecr:id/QuantityDialogPhone.Box":            "item_dialog.assert_dialog_open()",
    "ecr:id/ModifiersScreen.AddItemButton":      "modifiers.assert_on_modifiers()",
}


# ── Step → code lines ─────────────────────────────────────────────────────────

def _step_to_lines(step: Step, indent: str = "    ") -> List[str]:
    lines = [f"{indent}# Step {step.number}: {step.raw}"]
    resolved = resolve(step.target)

    if not resolved:
        lines.append(f"{indent}# TODO: Could not auto-resolve '{step.target}' — wire manually")
        lines.append("")
        return lines

    _screen_id, resource_id, screen_class = resolved
    instance_var, _ = SCREEN_INSTANCES[screen_class]

    if step.action == "tap":
        method = _TAP_METHODS.get(resource_id)
        if method:
            lines.append(f"{indent}{method}")
        else:
            lines.append(f"{indent}{instance_var}.tap('{resource_id}')")

    elif step.action == "assert":
        method = _ASSERT_METHODS.get(resource_id)
        if method:
            lines.append(f"{indent}{method}")
        else:
            lines.append(f"{indent}{instance_var}.assert_visible('{resource_id}')")

    elif step.action == "navigate":
        # Navigate = assert we land on the right screen
        method = _ASSERT_METHODS.get(resource_id)
        if method:
            lines.append(f"{indent}{method}")
        else:
            lines.append(f"{indent}{instance_var}.wait_for('{resource_id}')")

    elif step.action == "enter":
        value = step.value or "YOUR_VALUE_HERE"
        lines.append(f"{indent}{instance_var}.enter_text('{resource_id}', '{value}')")

    elif step.action == "scroll":
        lines.append(f"{indent}{instance_var}.scroll_down()")

    elif step.action == "wait":
        lines.append(f"{indent}{instance_var}.wait_for('{resource_id}')")

    else:
        lines.append(f"{indent}{instance_var}.tap('{resource_id}')")

    lines.append("")
    return lines


# ── File assembly ─────────────────────────────────────────────────────────────

def generate_test(ticket: ParsedTicket, output_dir: str) -> str:
    """
    Write a pytest file for the given ticket.
    Returns the absolute path to the written file.
    """
    # Collect which screen classes are actually needed
    needed: set[str] = set()
    for step in ticket.steps:
        r = resolve(step.target)
        if r:
            needed.add(r[2])
    if not needed:
        needed.add("CatalogScreen")

    # ── Imports block ─────────────────────────────────────────────────────
    import_lines: List[str] = [
        "import pytest",
        "import uiautomator2 as u2",
        "",
    ]
    for cls in sorted(needed):
        import_lines.append(SCREEN_IMPORTS[cls])
    import_lines.append("")

    # ── Screen instantiation inside test ─────────────────────────────────
    setup_lines: List[str] = []
    for cls in sorted(needed):
        var, init = SCREEN_INSTANCES[cls]
        setup_lines.append(f"    {var} = {init}")
    setup_lines.append("")

    # ── Test body — one block per step ────────────────────────────────────
    body_lines: List[str] = []
    for step in ticket.steps:
        body_lines.extend(_step_to_lines(step))

    # Final assertion from expected result
    if ticket.expected:
        body_lines.append("    # ── Expected result ──────────────────────────────────────────")
        for line in ticket.expected.splitlines():
            body_lines.append(f"    # {line.strip()}")
        body_lines.append("    # TODO: Add final assertion to verify the expected result above")
        body_lines.append("")

    # ── Function name ─────────────────────────────────────────────────────
    func_name = "test_" + re.sub(r"[^a-z0-9]+", "_", ticket.ticket_id.lower()).strip("_")

    # ── Assemble file ─────────────────────────────────────────────────────
    header = [
        '"""',
        f"Auto-generated test — {ticket.ticket_id}",
        f"Summary  : {ticket.summary}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "DO NOT edit this file by hand.",
        "Re-run the agent to regenerate from the latest ticket.",
        '"""',
        "",
    ]

    test_func = (
        [f"def {func_name}(app):"]
        + [f'    """{ticket.ticket_id}: {ticket.summary}"""', ""]
        + setup_lines
        + body_lines
    )

    all_lines = header + import_lines + ["", ""] + test_func
    content = "\n".join(all_lines) + "\n"

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"{func_name}.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

    return out_path


# ── lazy import fix ───────────────────────────────────────────────────────────
import re  # noqa: E402  (needed inside generate_test, placed here to avoid circular)
