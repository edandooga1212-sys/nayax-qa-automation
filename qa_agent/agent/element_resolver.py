"""
element_resolver.py
Maps natural-language step targets to concrete screen classes and resource IDs.
Add entries here as new screens and elements are discovered.
"""
from __future__ import annotations
from typing import Optional


# ── Keyword → (screen_id, resource_id, screen_class) ─────────────────────────
# Keys are lowercase substrings found in step target text.
# Longer / more specific keys should be listed first.

KEYWORD_MAP: dict[str, tuple[str, str, str]] = {
    # Catalog screen
    "search":          ("MainActivity_1", "ecr:id/CatalogScreen.Search",            "CatalogScreen"),
    "cart icon":       ("MainActivity_1", "ecr:id/CatalogScreen.Cart",               "CatalogScreen"),
    "cart":            ("MainActivity_1", "ecr:id/CatalogScreen.Cart",               "CatalogScreen"),
    "menu button":     ("MainActivity_1", "ecr:id/Other.TopBarMenuBtn",              "CatalogScreen"),
    "menu":            ("MainActivity_1", "ecr:id/Other.TopBarMenuBtn",              "CatalogScreen"),
    "top bar":         ("MainActivity_1", "ecr:id/TopBar.TopBar15",                  "CatalogScreen"),
    "title":           ("MainActivity_1", "ecr:id/Other.TopBarTitle",                "CatalogScreen"),
    "main button":     ("MainActivity_1", "ecr:id/Other.MainButton",                 "CatalogScreen"),
    "category":        ("MainActivity_1", "ecr:id/CategoryItem.ConstraintLayout",    "CatalogScreen"),
    "product":         ("MainActivity_1", "ecr:id/CatalogGridItem.Box",              "CatalogScreen"),
    "item":            ("MainActivity_1", "ecr:id/CatalogGridItem.Box",              "CatalogScreen"),
    "tab":             ("MainActivity_1", "ecr:id/NayaxTabLayout.Column",            "CatalogScreen"),
    "catalog":         ("MainActivity_1", "ecr:id/CatalogGridItem.Box",              "CatalogScreen"),

    # Exit / confirmation dialog
    "cancel":          ("MainActivity_2", "ecr:id/NayaxDialog.NegativeBtn",          "ExitDialogScreen"),
    "no":              ("MainActivity_2", "ecr:id/NayaxDialog.NegativeBtn",          "ExitDialogScreen"),
    "confirm":         ("MainActivity_2", "ecr:id/NayaxDialog.PositiveBtn",          "ExitDialogScreen"),
    "yes":             ("MainActivity_2", "ecr:id/NayaxDialog.PositiveBtn",          "ExitDialogScreen"),
    "dialog":          ("MainActivity_2", "ecr:id/NayaxDialog.PositiveBtn",          "ExitDialogScreen"),

    # Item quantity dialog
    "plus":            ("MainActivity_3", "ecr:id/QuantityDialogPhone.Image",        "ItemDialogScreen"),
    "increase":        ("MainActivity_3", "ecr:id/QuantityDialogPhone.Image",        "ItemDialogScreen"),
    "minus":           ("MainActivity_3", "ecr:id/QuantityDialogPhone.Image1",       "ItemDialogScreen"),
    "decrease":        ("MainActivity_3", "ecr:id/QuantityDialogPhone.Image1",       "ItemDialogScreen"),
    "quantity":        ("MainActivity_3", "ecr:id/QuantityDialogPhone.Box",          "ItemDialogScreen"),
    "next":            ("MainActivity_3", "ecr:id/QuantityDialogPhone.Box1",         "ItemDialogScreen"),

    # Modifiers screen
    "add item":        ("MainActivity_4", "ecr:id/ModifiersScreen.AddItemButton",    "ModifiersScreen"),
    "add to cart":     ("MainActivity_4", "ecr:id/ModifiersScreen.AddItemButton",    "ModifiersScreen"),
    "modifier":        ("MainActivity_4", "ecr:id/Modifiers.DefaultModifierItemImpl_1", "ModifiersScreen"),
    "option":          ("MainActivity_4", "ecr:id/Modifiers.DefaultModifierItemImpl_1", "ModifiersScreen"),
    "radio":           ("MainActivity_4", "ecr:id/Modifiers.DefaultModifierItemImplRadioButton_1", "ModifiersScreen"),
    "close":           ("MainActivity_4", "ecr:id/CloseButton.IconButton",           "ModifiersScreen"),

    # Navigation
    "back":            ("MainActivity_1", "com.android.systemui:id/back",            "CatalogScreen"),
}


# ── Screen class → (instance var name, constructor call) ─────────────────────

SCREEN_INSTANCES: dict[str, tuple[str, str]] = {
    "CatalogScreen":    ("catalog",     "CatalogScreen(app)"),
    "ExitDialogScreen": ("exit_dialog", "ExitDialogScreen(app)"),
    "ItemDialogScreen": ("item_dialog", "ItemDialogScreen(app)"),
    "ModifiersScreen":  ("modifiers",   "ModifiersScreen(app)"),
}

SCREEN_IMPORTS: dict[str, str] = {
    "CatalogScreen":    "from screens.catalog_screen import CatalogScreen",
    "ExitDialogScreen": "from screens.exit_dialog_screen import ExitDialogScreen",
    "ItemDialogScreen": "from screens.item_dialog_screen import ItemDialogScreen",
    "ModifiersScreen":  "from screens.modifiers_screen import ModifiersScreen",
}


def resolve(target: str) -> Optional[tuple[str, str, str]]:
    """
    Match a step target string against KEYWORD_MAP.
    Returns (screen_id, resource_id, screen_class) or None.
    Longer keyword matches are tried first (most specific wins).
    """
    target_lower = target.lower()
    # Sort by key length descending so "menu button" matches before "menu"
    for keyword, result in sorted(KEYWORD_MAP.items(), key=lambda x: -len(x[0])):
        if keyword in target_lower:
            return result
    return None
