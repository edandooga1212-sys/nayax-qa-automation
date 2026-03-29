"""Full QA suite runner — all test files."""
import sys, os, json, hashlib, importlib
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uiautomator2 as u2

from tests import ui_sanity, hardware_sanity, transaction_tests, nova_flows
from tests.generated import (
    test_trading_day, test_purchase, test_refund, test_top_up,
    test_attendance, test_attendance_clock, test_assign_customer,
    test_card_identification, test_catalog_management, test_reports,
    test_periodic_report, test_product_report, test_x_report, test_z_report,
    test_process_purchase, test_drawer_navigation,
    test_last_transactions, test_product_edit, test_payment_methods,
)

def log(msg):
    print(msg, flush=True)

device = u2.connect("af8e6020")
all_results = []

# ── Test result cache ─────────────────────────────────────────────────────────
# Stores the last run's results per section so we can skip sections that
# passed AND whose source code hasn't changed since. Saves significant time
# on re-runs when most tests are healthy.
#
# Cache file: test_run_cache.json  (sits next to test_run_log.txt)
# Format: { "SectionTitle": { "hash": "<md5 of module file>", "passed": true } }
# ─────────────────────────────────────────────────────────────────────────────
CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_run_cache.json")

def _load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_cache(cache):
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2)
    except Exception:
        pass

def _module_hash(module) -> str:
    """MD5 of the module's source file — detects if code changed since last run."""
    try:
        src = importlib.util.find_spec(module.__name__)
        if src and src.origin:
            with open(src.origin, "rb") as f:
                return hashlib.md5(f.read()).hexdigest()
    except Exception:
        pass
    return ""

result_cache = _load_cache()

def section(title, module, skip_if_cached=True):
    bar = "─" * max(0, 48 - len(title))
    current_hash = _module_hash(module)

    # ── Cache check ───────────────────────────────────────────────
    # If this section passed last time AND the file hasn't changed,
    # skip it and mark all its results as PASS (carry forward).
    if skip_if_cached and title in result_cache:
        cached = result_cache[title]
        if cached.get("passed") and cached.get("hash") == current_hash:
            print(f"\n── {title} {bar}")
            print(f"  ✓ CACHED — passed last run, code unchanged. Skipping.")
            all_results.append(("PASS", f"{title} (cached)", ""))
            return
    # ─────────────────────────────────────────────────────────────

    print(f"\n── {title} {bar}")
    section_results = []
    try:
        r = module.run(device, log)
        if r:
            section_results.extend(r)
            all_results.extend(r)
    except Exception as e:
        print(f"  SUITE ERROR: {e}")
        all_results.append(("ERROR", title, str(e)))
        section_results.append(("ERROR", title, str(e)))

    # Update cache for this section
    section_passed = all(r[0] == "PASS" for r in section_results) and len(section_results) > 0
    result_cache[title] = {"hash": current_hash, "passed": section_passed}
    _save_cache(result_cache)

print("\n" + "="*60)
print("   Nayax POS — Full QA Suite")
print("="*60)

section("Hardware Sanity",         hardware_sanity)
section("UI/UX Sanity",            ui_sanity)
section("Transaction Tests",       transaction_tests)
section("Nova 55F Flows",          nova_flows)
section("Trading Day",             test_trading_day)
section("Purchase Flow",           test_purchase)
section("Refund Flow",             test_refund)
section("Top Up",                  test_top_up)
section("Attendance",              test_attendance)
section("Attendance Clock",        test_attendance_clock)
section("Assign Customer",         test_assign_customer)
section("Card Identification",     test_card_identification)
section("Catalog Management",      test_catalog_management)
section("Reports",                 test_reports)
section("Periodic Report",         test_periodic_report)
section("Product Report",          test_product_report)
section("X Report",                test_x_report)
section("Z Report",                test_z_report)
section("TC-PUR: Process Purchase",test_process_purchase)
section("TC-DRW: Drawer Nav",      test_drawer_navigation)
section("TC-TXN: Last Transactions",test_last_transactions)
section("TC-PRD: Product Edit",    test_product_edit)
section("TC-PAY: Payment Methods", test_payment_methods)

passed = [r for r in all_results if r[0] == "PASS"]
failed = [r for r in all_results if r[0] in ("FAIL","ERROR")]

print("\n" + "="*60)
print(f"  RESULTS: {len(passed)}/{len(all_results)} passed  |  {len(failed)} failed")
print("="*60)

if failed:
    print("\nFAILED:")
    for r in failed:
        print(f"  {r[0]}  {r[1]}")
        if len(r) > 2:
            print(f"         {str(r[2])[:120]}")
else:
    print("\nAll tests passed!")

with open("test_run_log.txt", "w", encoding="utf-8") as f:
    f.write(f"Total: {len(all_results)}  Passed: {len(passed)}  Failed: {len(failed)}\n\n")
    for r in all_results:
        f.write(f"{r[0]:6}  {r[1]}\n")
        if len(r) > 2:
            f.write(f"         {r[2]}\n")

print("\nLog saved -> test_run_log.txt")
