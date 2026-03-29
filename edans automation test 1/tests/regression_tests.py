"""
Regression Tests — Nayax POS (com.nayax.pos)
Runs all test suites and compares results against a saved baseline.
If a test was passing before and now fails, it is flagged as a REGRESSION.
"""
import json
import os
import time

BASELINE_FILE = os.path.join(os.path.dirname(__file__), "..", "results", "baseline.json")


def _load_baseline():
    if not os.path.exists(BASELINE_FILE):
        return None
    with open(BASELINE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_baseline(results):
    os.makedirs(os.path.dirname(BASELINE_FILE), exist_ok=True)
    data = {
        "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "results": {r[1]: r[0] for r in results}
    }
    with open(BASELINE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return data


def run(all_results, log):
    """
    Compare all_results against baseline.
    all_results: flat list of (status, name) or (status, name, reason) tuples.
    """
    log("\n── Regression Analysis ─────────────────")

    baseline = _load_baseline()

    if baseline is None:
        log("  No baseline found — saving current results as baseline.")
        data = _save_baseline(all_results)
        log(f"  Baseline saved: {len(data['results'])} tests recorded.")
        log(f"  Next run will compare against this baseline.\n")
        return []

    baseline_results = baseline["results"]
    log(f"  Comparing against baseline from: {baseline.get('saved_at', 'unknown')}")

    regressions = []
    improvements = []
    unchanged_pass = []
    unchanged_fail = []

    for r in all_results:
        name = r[1]
        current = r[0]
        previous = baseline_results.get(name)

        if previous is None:
            log(f"  NEW   {name}")
            continue

        if previous == "PASS" and current == "FAIL":
            reason = r[2] if len(r) > 2 else ""
            regressions.append((name, reason))
        elif previous == "FAIL" and current == "PASS":
            improvements.append(name)
        elif current == "PASS":
            unchanged_pass.append(name)
        else:
            unchanged_fail.append(name)

    # Print regressions
    if regressions:
        log(f"\n  ❌ REGRESSIONS ({len(regressions)}) — was passing, now failing:")
        for name, reason in regressions:
            short = str(reason)[:80] if reason else ""
            log(f"    ✘ {name}")
            if short:
                log(f"      Reason: {short}")
    else:
        log("  ✅ No regressions detected!")

    # Print improvements
    if improvements:
        log(f"\n  ✅ FIXED ({len(improvements)}) — was failing, now passing:")
        for name in improvements:
            log(f"    ✔ {name}")

    # Summary
    log(f"\n  Summary:")
    log(f"    Regressions  : {len(regressions)}")
    log(f"    Fixed        : {len(improvements)}")
    log(f"    Still passing: {len(unchanged_pass)}")
    log(f"    Still failing: {len(unchanged_fail)}")

    return regressions
