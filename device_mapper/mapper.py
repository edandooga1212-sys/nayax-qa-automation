# mapper.py — Stores and organises all discovered screens and elements in memory.

class ElementMapper:
    def __init__(self):
        # screen_name → { activity, path, screenshot, elements: [...] }
        self.screens = {}

    def add_screen(self, screen_name, data):
        """Save a screen and its elements."""
        self.screens[screen_name] = data
        count = len(data.get("elements", []))
        print(f"[Mapper] Saved '{screen_name}' — {count} element(s)")

    def total_elements(self):
        return sum(len(s.get("elements", [])) for s in self.screens.values())

    def find_by_text(self, text):
        """Search all screens for an element with a given label."""
        results = []
        for screen_name, data in self.screens.items():
            for elem in data.get("elements", []):
                if elem.get("text") == text or elem.get("content_desc") == text:
                    results.append({"screen": screen_name, **elem})
        return results

    def find_by_resource_id(self, resource_id):
        """Search all screens for an element with a given resource ID."""
        results = []
        for screen_name, data in self.screens.items():
            for elem in data.get("elements", []):
                if elem.get("resource_id") == resource_id:
                    results.append({"screen": screen_name, **elem})
        return results

    def summary(self):
        lines = [f"  {'SCREEN':<40} {'ELEMENTS':>8}"]
        lines.append("  " + "-" * 50)
        for name, data in self.screens.items():
            path  = " > ".join(data.get("path", []))
            count = len(data.get("elements", []))
            lines.append(f"  {name:<40} {count:>8}   [{path}]")
        lines.append("  " + "-" * 50)
        lines.append(f"  {'TOTAL':<40} {self.total_elements():>8}")
        return "\n".join(lines)
