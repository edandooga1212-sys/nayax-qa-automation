"""Run transaction tests only."""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

import uiautomator2 as u2
from tests import transaction_tests

def log(msg): print(msg)

device = u2.connect("af8e6020")
results = transaction_tests.run(device, log)

passed = [r for r in results if r[0] == "PASS"]
failed = [r for r in results if r[0] == "FAIL"]

print(f"\nRESULTS: {len(passed)}/{len(results)} passed  |  {len(failed)} failed")
if failed:
    print("\nFAILED:")
    for r in failed:
        print(f"  ✘ {r[1]}: {r[2] if len(r) > 2 else ''}")
