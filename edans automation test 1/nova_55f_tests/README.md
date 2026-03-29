# Nova 55F Tests

Organized test files for the Nayax Nova 55F POS device.

## Core Tests
- ui_sanity.py — screen loads, navigation
- hardware_sanity.py — device + ADB checks
- transaction_tests.py — payment flows
- nova_flows.py — human-like cashier flows
- regression_tests.py — catch regressions

## Generated Tests (run from tests/generated/)
- test_process_purchase.py
- test_refund.py
- test_payment_methods.py
- test_attendance_clock.py
- test_trading_day.py
- test_x_report.py / test_z_report.py
- test_product_report.py / test_periodic_report.py
- test_assign_customer.py
- test_catalog_management.py
- test_drawer_navigation.py

## Run a single test
```
cd "edans automation test 1"
python -c "import uiautomator2 as u2; from tests.generated import test_refund; d=u2.connect('af8e6020'); test_refund.run(d, print)"
```
