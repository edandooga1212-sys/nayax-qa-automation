"""Full QA suite runner — all test files."""
import sys, os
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

def section(title, module):
    bar = "─" * max(0, 48 - len(title))
    print(f"\n── {title} {bar}")
    try:
        r = module.run(device, log)
        if r:
            all_results.extend(r)
    except Exception as e:
        print(f"  SUITE ERROR: {e}")
        all_results.append(("ERROR", title, str(e)))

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
