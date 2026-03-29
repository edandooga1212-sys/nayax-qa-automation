"""Run all tests from CLI and print results."""
import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))

import uiautomator2 as u2
from tests import ui_sanity, hardware_sanity, transaction_tests, nova_flows
from tests.generated import (
    test_trading_day, test_purchase, test_refund, test_top_up,
    test_attendance, test_calculator_extras, test_assign_customer,
    test_card_identification, test_sms_notifications,
    test_catalog_management, test_reports,
)

def log(msg):
    print(msg)

device = u2.connect("af8e6020")

print("\n" + "="*60)
print("   Nayax POS — Full QA Suite")
print("="*60)

all_results = []

print("\n── Hardware Sanity Tests ───────────────────────────────")
r = hardware_sanity.run(device, log)
all_results.extend(r)

print("\n── UI/UX Sanity Tests ──────────────────────────────────")
r = ui_sanity.run(device, log)
all_results.extend(r)

print("\n── Transaction Tests ───────────────────────────────────")
r = transaction_tests.run(device, log)
all_results.extend(r)

print("\n── Nova 55F Flow Tests ─────────────────────────────────")
r = nova_flows.run(device, log)
all_results.extend(r)

print("\n── Generated: Trading Day ──────────────────────────────")
r = test_trading_day.run(device, log)
all_results.extend(r)

print("\n── Generated: Purchase Flow ────────────────────────────")
r = test_purchase.run(device, log)
all_results.extend(r)

print("\n── Generated: Refund Flow ──────────────────────────────")
r = test_refund.run(device, log)
all_results.extend(r)

print("\n── Generated: Top Up ───────────────────────────────────")
r = test_top_up.run(device, log)
all_results.extend(r)

print("\n── Generated: Attendance Clock ─────────────────────────")
r = test_attendance.run(device, log)
all_results.extend(r)

print("\n── Generated: Calculator Extras ────────────────────────")
r = test_calculator_extras.run(device, log)
all_results.extend(r)

print("\n── Generated: Assign Customer ──────────────────────────")
r = test_assign_customer.run(device, log)
all_results.extend(r)

print("\n── Generated: Card Identification ─────────────────────")
r = test_card_identification.run(device, log)
all_results.extend(r)

print("\n── Generated: SMS Notifications ────────────────────────")
r = test_sms_notifications.run(device, log)
all_results.extend(r)

print("\n── Generated: Catalog Management ──────────────────────")
r = test_catalog_management.run(device, log)
all_results.extend(r)

print("\n── Generated: Reports (X/Z/Periodic/Product) ──────────")
r = test_reports.run(device, log)
all_results.extend(r)

passed = [r for r in all_results if r[0] == "PASS"]
failed = [r for r in all_results if r[0] == "FAIL"]

print("\n" + "="*60)
print(f"  RESULTS: {len(passed)}/{len(all_results)} passed  |  {len(failed)} failed")
print("="*60)

if failed:
    print("\nFAILED TESTS:")
    for r in failed:
        print(f"  FAIL  {r[1]}: {r[2] if len(r) > 2 else ''}")
else:
    print("\nAll tests passed!")
