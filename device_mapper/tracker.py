# tracker.py — Remembers which screens have already been visited to prevent infinite loops.

import hashlib
import time


class ScreenTracker:
    def __init__(self):
        self.visited   = set()      # Set of screen hashes already explored
        self.visit_count = 0        # Total number of unique screens found
        self.history   = []         # Ordered list of signature dicts (for debugging)

    def get_signature(self, device):
        """
        Create a fingerprint for the current screen.
        Uses: activity name + a quick hash of the top portion of the UI tree.
        Two screens are "the same" if both their activity AND their content match.
        """
        activity = "Unknown"
        package  = "Unknown"
        try:
            info     = device.app_current()
            activity = info.get("activity", "Unknown")
            package  = info.get("package",  "Unknown")
            # Relative activity names start with '.' — make them absolute
            if activity.startswith("."):
                activity = package + activity
        except Exception:
            pass

        # Build a fingerprint from the unique resource IDs visible on screen.
        # This is far more reliable than slicing raw XML, because two different
        # screens almost always have a different set of element IDs — even if
        # the raw XML header bytes look the same.
        fingerprint = str(time.time())   # fallback
        try:
            import xml.etree.ElementTree as ET
            raw  = device.dump_hierarchy(compressed=True)
            root = ET.fromstring(raw)
            ids  = sorted(set(
                n.attrib.get("resource-id", "")
                for n in root.iter("node")
                if n.attrib.get("resource-id", "")
            ))
            fingerprint = hashlib.md5("|".join(ids).encode()).hexdigest()[:16]
        except Exception:
            pass

        sig_hash = hashlib.md5(f"{activity}|{fingerprint}".encode()).hexdigest()[:16]

        return {
            "activity":    activity,
            "package":     package,
            "fingerprint": fingerprint,
            "hash":        sig_hash,
        }

    def is_visited(self, signature):
        return signature["hash"] in self.visited

    def mark_visited(self, signature):
        self.visited.add(signature["hash"])
        self.visit_count += 1
        self.history.append(signature)

    @property
    def total_visited(self):
        return len(self.visited)
