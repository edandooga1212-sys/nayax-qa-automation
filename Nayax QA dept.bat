@echo off
title Nayax QA Agent Platform

echo.
echo  ============================================================
echo   NAYAX QA AGENT PLATFORM  —  All Tools
echo  ============================================================
echo.
echo  ── TEST RUNNER ──────────────────────────────────────────────
echo   1. Full Suite          (run ALL tests — daily use)
echo   2. Payment Methods     (Cash, Credit Card, Quick Cash, Gift Card)
echo   3. Attendance Clock    (clock in/out tests)
echo.
echo  ── AI AGENTS ────────────────────────────────────────────────
echo   4. Smart Run           (run tests + auto-analyze failures)
echo   5. Full Pipeline       (explore + generate + run + analyze)
echo   6. Explore App         (Agent 1 — AI maps every button)
echo   7. Generate Tests      (Agent 2 — AI writes test files)
echo   8. Run Tests (Agent)   (Agent 3 — AI-driven test runner)
echo   9. Analyze Failures    (Agent 4 — AI diagnoses failures)
echo.
echo  ── DEVICE MAPPER  (UI + Screen Recording) ───────────────────
echo   10. Auto-Map App       (auto-explore every screen + screenshot)
echo   11. Watch Mode         (YOU navigate — it silently records)
echo.
echo  ── QA AGENT (Jira → Tests) ──────────────────────────────────
echo   12. Jira Ticket → Test (paste a Jira ticket, get a test file)
echo.
echo  ── STATUS ───────────────────────────────────────────────────
echo   13. Check Status       (see what output files exist)
echo.
echo  ── RUFLO AI AGENTS (Advanced) ───────────────────────────────
echo   14. Code Review        (AI reviews all tests against the 8 rules)
echo   15. Auto-Fix Failures  (AI swarm reads FAILED_TESTS.py and fixes them)
echo   16. Optimize Tests     (AI finds slow, flaky, or duplicate tests)
echo   17. Swarm Pipeline     (Full pipeline with 5 AI agents in parallel)
echo.
set /p choice="Enter choice (1-17) or press Enter for Full Suite: "

if "%choice%"=="" goto fullsuite
if "%choice%"=="1"  goto fullsuite
if "%choice%"=="2"  goto payment
if "%choice%"=="3"  goto attendance
if "%choice%"=="4"  goto smart
if "%choice%"=="5"  goto full
if "%choice%"=="6"  goto explore
if "%choice%"=="7"  goto generate
if "%choice%"=="8"  goto agentrun
if "%choice%"=="9"  goto analyze
if "%choice%"=="10" goto automap
if "%choice%"=="11" goto watch
if "%choice%"=="12" goto jiratest
if "%choice%"=="13" goto status
if "%choice%"=="14" goto codereview
if "%choice%"=="15" goto autofix
if "%choice%"=="16" goto optimize
if "%choice%"=="17" goto swarmpipeline
goto fullsuite

:: ─────────────────────────────────────────────────────────────
::  TEST RUNNER
:: ─────────────────────────────────────────────────────────────

:fullsuite
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Full Test Suite (all tests)...
echo.
python run_full_suite.py
goto end

:payment
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Payment Methods tests (Cash, Credit Card, Quick Cash, Gift Card)...
echo  NOTE: Fill in card details at top of test_payment_methods.py before running Credit Card.
echo.
python -c "import uiautomator2 as u2; from tests.generated import test_payment_methods; d=u2.connect('af8e6020'); test_payment_methods.run(d, print)"
goto end

:attendance
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Attendance Clock tests...
echo.
python -c "import uiautomator2 as u2; from tests.generated import test_attendance_clock; d=u2.connect('af8e6020'); test_attendance_clock.run(d, print)"
goto end

:: ─────────────────────────────────────────────────────────────
::  AI AGENTS
:: ─────────────────────────────────────────────────────────────

:smart
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Smart Run (tests + auto-analysis)...
echo.
python run_agents.py --smart
goto end

:full
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Full Pipeline (all 4 agents)...
echo.
python run_agents.py --all
goto end

:explore
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: App Explorer (AI maps every screen)...
echo.
python run_agents.py --explore
goto end

:generate
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Test Generator (AI writes test files)...
echo.
python run_agents.py --generate
goto end

:agentrun
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: AI-Driven Test Runner (Agent 3)...
echo.
python run_agents.py --run
goto end

:analyze
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Failure Analysis (Agent 4 — diagnoses last failures)...
echo.
python run_agents.py --analyze
goto end

:: ─────────────────────────────────────────────────────────────
::  DEVICE MAPPER
:: ─────────────────────────────────────────────────────────────

:automap
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\device_mapper"
echo.
echo  Running: Auto-Map Mode...
echo  The tool will navigate the app itself, screenshot every screen,
echo  and build a full map of every button and element it finds.
echo.
python main.py
goto end

:watch
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\device_mapper"
echo.
echo  Running: Watch Mode (passive recorder)...
echo  Navigate the app yourself — this tool silently records every
echo  screen you visit and saves screenshots + element data.
echo  Press Ctrl+C when done.
echo.
python watch.py
goto end

:: ─────────────────────────────────────────────────────────────
::  QA AGENT — Jira to Tests
:: ─────────────────────────────────────────────────────────────

:jiratest
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\qa_agent"
echo.
echo  Running: Jira Ticket to Test Generator...
echo  Paste your Jira ticket content when prompted.
echo  The agent will generate a ready-to-run test file.
echo.
python run_agent.py
goto end

:: ─────────────────────────────────────────────────────────────
::  STATUS
:: ─────────────────────────────────────────────────────────────

:status
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
python run_agents.py --status
goto end

:: ─────────────────────────────────────────────────────────────
::  RUFLO AI AGENTS
:: ─────────────────────────────────────────────────────────────

:codereview
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Ruflo Code Review...
echo  AI will scan every test file against your 8 hard-won rules:
echo    - 7-iteration scroll for Attendance Clock
echo    - Attendance shows employee list first
echo    - ECR management is ONLY in the Tables tab
echo    - Use no-modifier items first (Pasta, Salad)
echo    - Use resource IDs for payment methods
echo    - No .child_count (use .exists or .count)
echo    - _dismiss_exit_dialog alias must exist
echo    - Hebrew fallbacks on all text checks
echo.
npx claude-flow@alpha sparc run "You are reviewing the Nayax POS test suite. Check every .py file in the tests/ and tests/generated/ folders for these exact rules: RULE 1 - Scroll to find Attendance Clock must use 7 iterations with coordinate swipe(360,550,360,350), not swipe_ext and not 3 iterations. RULE 2 - After opening Attendance Clock, never assert Clock In exists immediately - check for employee list or PIN screen first using resourceId ecr:id/PhoneScreen.EmployeeList. RULE 3 - ECR management must only be accessed from the Tables tab hamburger, never from the Catalog tab hamburger. RULE 4 - When adding items to cart, never tap the first item blindly (it may be Extra Large Pizza with modifier) - always try Pasta, Salad, or Medium Pizza first. RULE 5 - Payment method buttons must use resource IDs: Cash=ecr:id/PaymentScreen.MethodsList.Cash, CreditCard=ecr:id/PaymentScreen.MethodsList.CreditCard, QuickCash=ecr:id/PaymentScreen.MethodsList.QuickCash, GiftCard=ecr:id/PaymentScreen.MethodsList.StoreVoucher. RULE 6 - Never use .child_count - use .exists or .count instead. RULE 7 - In transaction_tests.py, the line _dismiss_exit_dialog = _dismiss_any_dialog must exist right after the _dismiss_any_dialog function. RULE 8 - All device(text=...) checks need Hebrew fallbacks, e.g. device(text='Cash').exists or device(text='מזומן').exists. List every file and line number that violates any rule."
goto end

:autofix
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Ruflo Auto-Fix Failures...
echo  AI swarm will read FAILED_TESTS.py and fix every broken test.
echo  This may take several minutes — 5 agents working in parallel.
echo.
npx claude-flow@alpha swarm "Read the file FAILED_TESTS.py in the current directory. For every test marked as NEEDS MANUAL FIX, INVESTIGATE, or BROKEN, open its source file and fix the problem. Apply these rules when fixing: use 7-iteration coordinate swipe for Attendance Clock, check for employee list screen before Clock In button, always use no-modifier items (Pasta/Salad/Medium Pizza) when adding items to cart, use resource IDs for payment buttons, add Hebrew fallbacks to all text checks, ensure _dismiss_exit_dialog alias exists in transaction_tests.py. After fixing each file, save it. Print a summary of every fix made." --agents 5
goto end

:optimize
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Ruflo Test Optimizer...
echo  AI will find tests that are slow, duplicated, or likely to be flaky.
echo.
npx claude-flow@alpha sparc run "Analyze all Python test files in the tests/ and tests/generated/ folders. Find: 1) Tests with too many time.sleep() calls that could be made faster. 2) Tests that test the same thing as another test (duplicates). 3) Tests that rely on text matching without resource ID fallback (fragile). 4) Tests with hardcoded waits longer than 3 seconds. 5) Any test missing a proper cleanup step that could leave the app in a broken state for the next test. For each issue found, explain the problem and suggest the fix in plain English. Do not change any files — just report."
goto end

:swarmpipeline
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
echo.
echo  Running: Ruflo Swarm Pipeline...
echo  5 AI agents running the full pipeline in parallel.
echo  This is the most powerful mode — use it when you want maximum speed.
echo.
npx claude-flow@alpha swarm "Run the full Nayax QA pipeline in parallel: Agent 1 - read agent_output/app_map.json and check if it needs updating. Agent 2 - check tests/generated/ for any missing test files based on the app map. Agent 3 - read agent_output/failure_analysis_report.json and summarize the latest failures. Agent 4 - check all test files for violations of the 8 test pattern rules (scroll iterations, attendance screen, ECR tab, item modifiers, payment resource IDs, child_count, dismiss alias, Hebrew fallbacks). Agent 5 - generate a status report summarizing what is passing, what is failing, and what needs attention next. Save the combined report to agent_output/swarm_report.txt" --agents 5
goto end

:end
echo.
echo  Done.
pause
