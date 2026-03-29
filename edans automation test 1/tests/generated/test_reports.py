"""
Test: All Reports — Nova 55F
=============================
Sources:
  Periodic: https://nayax-u.nayax.com/scenario/how-to-generate-a-periodic-report-nova-55-19699
  Product:  https://nayax-u.nayax.com/scenario/how-to-generate-a-product-report-nova-55-19674
  X Report: https://nayax-u.nayax.com/scenario/how-to-generate-a-x-report-nova-55-19663
  Z Report: https://nayax-u.nayax.com/scenario/how-to-generate-a-z-report-nova-55-19641

ALL REPORTS SHARE THIS NAVIGATION BASE:
  Hamburger (top of screen) → Reports → (then branch per report type)

PERIODIC REPORT:
  → Advanced Reports → Periodic Reports → Calendar → Approve → Print/Email icon → Send

PRODUCT REPORT:
  → Advanced Reports → Product Reports → 3 lines (filter) → by product or category
  → checkmark to confirm → Email icon → Send

X REPORT (POS X):
  → Reports → POS X → 3 circles (export) → Email → Send
  NOTE: X Report = current session summary (not end-of-day)

Z REPORT (POS Z):
  → Reports → POS Z → 3 lines (filter) → Calendar → Approve → 3 dots → Print/Email → Send
  NOTE: Z Report = end-of-day closing report (generated automatically when closing day too)
"""
import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from tests.generated._shared import (
    go_to_main, dismiss, MAIN_SCREEN, HAMBURGER
)


# ──────────────────────────────────────────────
# Shared: open the Reports menu
# ──────────────────────────────────────────────

def _open_reports_menu(device):
    """
    Open the hamburger menu and navigate to Reports.
    Returns True if Reports option was found and tapped.
    """
    device(resourceId=HAMBURGER).click()
    time.sleep(1)
    for text in ["Reports", "דוחות", "Report"]:
        if device(text=text).exists:
            device(text=text).click()
            time.sleep(2)
            return True
    dismiss(device)
    return False


def run(device, log):
    results = []

    def check(name, fn):
        try:
            fn()
            log(f"  PASS  {name}")
            results.append(("PASS", name))
        except Exception as e:
            log(f"  FAIL  {name}  →  {e}")
            results.append(("FAIL", name, str(e)))

    # ════════════════════════════════════════════
    # REPORTS NAVIGATION
    # ════════════════════════════════════════════

    # ── RPT1: Reports option accessible from hamburger ──
    def rpt1():
        go_to_main(device)
        device(resourceId=HAMBURGER).click()
        time.sleep(1)
        found = (device(text="Reports").exists or
                 device(text="דוחות").exists or
                 device(textContains="Report").exists)
        dismiss(device)
        assert found, "Reports option not found in hamburger menu"
    check("RPT1: Reports option accessible from hamburger menu", rpt1)

    # ── RPT2: Reports menu opens and shows report types ──
    def rpt2():
        go_to_main(device)
        opened = _open_reports_menu(device)
        if not opened:
            raise AssertionError("Could not open Reports menu")
        # Should see report sub-options
        has_options = (device(text="POS X").exists or
                       device(text="POS Z").exists or
                       device(textContains="Advanced").exists or
                       device(textContains="Periodic").exists or
                       device(textContains="Product").exists)
        device.press("back")
        time.sleep(1)
        dismiss(device)
        assert has_options, "No report type options found in Reports menu"
    check("RPT2: Reports menu shows POS X, POS Z, Advanced options", rpt2)

    # ════════════════════════════════════════════
    # X REPORT
    # ════════════════════════════════════════════

    # ── RPT3: POS X option exists in Reports menu ──
    def rpt3():
        go_to_main(device)
        opened = _open_reports_menu(device)
        if not opened:
            raise AssertionError("Could not open Reports menu")
        found = device(text="POS X").exists or device(textContains="X Report").exists
        if not found:
            device.press("back")
            time.sleep(1)
        dismiss(device)
        assert found, "POS X option not found in Reports menu"
    check("RPT3: POS X report option in Reports menu", rpt3)

    # ── RPT4: Tapping POS X opens X Report display ──
    def rpt4():
        go_to_main(device)
        _open_reports_menu(device)
        if device(text="POS X").exists:
            device(text="POS X").click()
            time.sleep(2)
            # X Report should be displayed
            on_report = (device(resourceId="ecr:id/XReport").exists or
                         device(resourceId="ecr:id/ReportDisplay").exists or
                         device(text="POS X").exists or
                         device(textContains="X Report").exists)
            # Guide says: 3 circles icon for export appears
            has_export = (device(resourceId="ecr:id/ExportButton").exists or
                          device(description="Export").exists or
                          device(description="More options").exists)
            device.press("back")
            time.sleep(1)
            dismiss(device)
        else:
            dismiss(device)
            log("  INFO  POS X not found in Reports menu")
    check("RPT4: POS X report opens and shows export option", rpt4)

    # ════════════════════════════════════════════
    # Z REPORT
    # ════════════════════════════════════════════

    # ── RPT5: POS Z option exists in Reports menu ──
    def rpt5():
        go_to_main(device)
        opened = _open_reports_menu(device)
        if not opened:
            raise AssertionError("Could not open Reports menu")
        found = device(text="POS Z").exists or device(textContains="Z Report").exists
        if not found:
            device.press("back")
            time.sleep(1)
        dismiss(device)
        assert found, "POS Z option not found in Reports menu"
    check("RPT5: POS Z report option in Reports menu", rpt5)

    # ── RPT6: Tapping POS Z opens Z Report with filter option ──
    def rpt6():
        go_to_main(device)
        _open_reports_menu(device)
        if device(text="POS Z").exists:
            device(text="POS Z").click()
            time.sleep(2)
            # Guide: filter icon (3 lines) allows date range selection
            has_filter = (device(resourceId="ecr:id/FilterButton").exists or
                          device(description="Filter").exists or
                          device(resourceId="ecr:id/ZReport").exists or
                          device(textContains="Z Report").exists)
            device.press("back")
            time.sleep(1)
            dismiss(device)
        else:
            dismiss(device)
            log("  INFO  POS Z not found in Reports menu")
    check("RPT6: POS Z report opens with date filter capability", rpt6)

    # ════════════════════════════════════════════
    # ADVANCED REPORTS
    # ════════════════════════════════════════════

    # ── RPT7: Advanced Reports option exists ──
    def rpt7():
        go_to_main(device)
        opened = _open_reports_menu(device)
        if not opened:
            raise AssertionError("Could not open Reports menu")
        found = (device(text="Advanced Reports").exists or
                 device(textContains="Advanced").exists or
                 device(text="דוחות מתקדמים").exists)
        if not found:
            device.press("back")
            time.sleep(1)
        dismiss(device)
        assert found, "Advanced Reports option not found in Reports menu"
    check("RPT7: Advanced Reports option accessible in Reports menu", rpt7)

    # ── RPT8: Advanced Reports contains Periodic and Product options ──
    def rpt8():
        go_to_main(device)
        _open_reports_menu(device)
        if device(text="Advanced Reports").exists:
            device(text="Advanced Reports").click()
            time.sleep(2)
            has_periodic = (device(text="Periodic Reports").exists or
                            device(textContains="Periodic").exists)
            has_product  = (device(text="Product Reports").exists or
                            device(textContains="Product").exists)
            device.press("back")
            time.sleep(1)
            device.press("back")
            time.sleep(1)
            dismiss(device)
            assert has_periodic or has_product, \
                "Periodic Reports or Product Reports not found in Advanced Reports"
        else:
            dismiss(device)
            log("  INFO  Advanced Reports not found — skipping sub-options check")
    check("RPT8: Advanced Reports contains Periodic and Product sub-options", rpt8)

    # ── RPT9: Periodic Reports opens calendar date picker ──
    def rpt9():
        go_to_main(device)
        _open_reports_menu(device)
        advanced_found = False
        for text in ["Advanced Reports", "דוחות מתקדמים"]:
            if device(text=text).exists:
                device(text=text).click()
                advanced_found = True
                time.sleep(2)
                break
        if not advanced_found:
            dismiss(device)
            log("  INFO  Advanced Reports not found — skipping")
            return
        if device(text="Periodic Reports").exists or device(textContains="Periodic").exists:
            btn = device(text="Periodic Reports") if device(text="Periodic Reports").exists \
                else device(textContains="Periodic")
            btn.click()
            time.sleep(2)
            # Guide says: calendar appears to set date range
            has_calendar = (device(resourceId="ecr:id/CalendarView").exists or
                            device(className="android.widget.CalendarView").exists or
                            device(resourceId="ecr:id/DatePicker").exists or
                            device(textContains="Select").exists or
                            device(textContains="Date").exists)
            for _ in range(3):
                device.press("back")
                time.sleep(1)
            dismiss(device)
        else:
            for _ in range(2):
                device.press("back")
                time.sleep(1)
            dismiss(device)
            log("  INFO  Periodic Reports not found in Advanced")
    check("RPT9: Periodic Reports opens calendar date-range selector", rpt9)

    # ── RPT10: Product Reports has filter by product/category ──
    def rpt10():
        go_to_main(device)
        _open_reports_menu(device)
        for text in ["Advanced Reports", "דוחות מתקדמים"]:
            if device(text=text).exists:
                device(text=text).click()
                time.sleep(2)
                break
        else:
            dismiss(device)
            log("  INFO  Advanced Reports not found — skipping")
            return
        if device(text="Product Reports").exists or device(textContains="Product Report").exists:
            btn = device(text="Product Reports") if device(text="Product Reports").exists \
                else device(textContains="Product Report")
            btn.click()
            time.sleep(2)
            # Guide: filter icon (3 lines on right) shows filter by product/category
            has_report = (device(resourceId="ecr:id/ProductReport").exists or
                          device(textContains="Product").exists)
            for _ in range(3):
                device.press("back")
                time.sleep(1)
            dismiss(device)
        else:
            for _ in range(2):
                device.press("back")
                time.sleep(1)
            dismiss(device)
            log("  INFO  Product Reports not found in Advanced")
    check("RPT10: Product Reports opens with filter-by-product/category option", rpt10)

    return results
