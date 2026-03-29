@echo off
title Nayax QA — Control Center
chcp 65001 >nul 2>&1
mode con: cols=70 lines=52

:: ── Enable ANSI colors ─────────────────────────────────────────────
for /f %%a in ('echo prompt $E ^| cmd') do set "E=%%a"
set "RESET=%E%[0m"
set "BOLD=%E%[1m"
set "DIM=%E%[2m"
set "GREEN=%E%[92m"
set "CYAN=%E%[96m"
set "YELLOW=%E%[93m"
set "MAGENTA=%E%[95m"
set "RED=%E%[91m"
set "WHITE=%E%[97m"
set "GRAY=%E%[90m"
set "BG_DARK=%E%[40m"

:menu
cls
echo.
echo  %CYAN%╔══════════════════════════════════════════════════════════════╗%RESET%
echo  %CYAN%║%RESET%  %WHITE%%BOLD%  🤖  NAYAX QA AGENT PLATFORM%RESET%                               %CYAN%║%RESET%
echo  %CYAN%║%RESET%  %GRAY%  Nova 55F  ·  Android 10  ·  af8e6020%RESET%                      %CYAN%║%RESET%
echo  %CYAN%╚══════════════════════════════════════════════════════════════╝%RESET%
echo.
echo  %GRAY%── TEST RUNNER ──────────────────────────────────────────────────%RESET%
echo   %GREEN%1%RESET%  Full Suite          %GRAY%run ALL 22 test sections (daily use)%RESET%
echo   %GREEN%2%RESET%  Payment Methods     %GRAY%Cash · Credit · Quick Cash · Gift Card%RESET%
echo   %GREEN%3%RESET%  Attendance Clock    %GRAY%clock in / clock out tests%RESET%
echo   %GREEN%4%RESET%  Nova 55F Tests      %GRAY%organized tests by flow category%RESET%
echo.
echo  %GRAY%── AI AGENTS ────────────────────────────────────────────────────%RESET%
echo   %CYAN%5%RESET%  Smart Run           %GRAY%tests + auto-analyze + auto-fix failures%RESET%
echo   %CYAN%6%RESET%  Full Pipeline       %GRAY%explore + generate + run + analyze%RESET%
echo   %CYAN%7%RESET%  Explore App         %GRAY%Agent 1 — AI maps every screen%RESET%
echo   %CYAN%8%RESET%  Generate Tests      %GRAY%Agent 2 — AI writes test files%RESET%
echo   %CYAN%9%RESET%  Run Tests (Agent)   %GRAY%Agent 3 — AI-driven runner%RESET%
echo   %CYAN%10%RESET% Analyze Failures    %GRAY%Agent 4 — AI diagnoses failures%RESET%
echo.
echo  %GRAY%── DEVICE MAPPER ────────────────────────────────────────────────%RESET%
echo   %YELLOW%11%RESET% Auto-Map App        %GRAY%AI explores every screen + screenshots%RESET%
echo   %YELLOW%12%RESET% Watch Mode          %GRAY%you navigate — it silently records%RESET%
echo.
echo  %GRAY%── QA AGENT (Jira → Tests) ──────────────────────────────────────%RESET%
echo   %YELLOW%13%RESET% Jira → Test File    %GRAY%paste a ticket, get a test file%RESET%
echo.
echo  %GRAY%── STATUS ───────────────────────────────────────────────────────%RESET%
echo   %WHITE%14%RESET% Check Status        %GRAY%see what output files exist%RESET%
echo.
echo  %GRAY%── RUFLO AI SWARM ───────────────────────────────────────────────%RESET%
echo   %MAGENTA%15%RESET% Code Review         %GRAY%AI checks all tests against 8 rules%RESET%
echo   %MAGENTA%16%RESET% Auto-Fix Failures   %GRAY%swarm reads FAILED_TESTS.py + fixes%RESET%
echo   %MAGENTA%17%RESET% Optimize Tests      %GRAY%find slow · flaky · duplicate tests%RESET%
echo   %MAGENTA%18%RESET% Swarm Pipeline      %GRAY%full pipeline — 5 agents in parallel%RESET%
echo.
echo  %GRAY%────────────────────────────────────────────────────────────────%RESET%
set /p "choice=  %WHITE%Enter choice (1-18) or Enter for Full Suite:%RESET%  "

if "%choice%"==""  goto fullsuite
if "%choice%"=="1"  goto fullsuite
if "%choice%"=="2"  goto payment
if "%choice%"=="3"  goto attendance
if "%choice%"=="4"  goto nova55f
if "%choice%"=="5"  goto smart
if "%choice%"=="6"  goto full
if "%choice%"=="7"  goto explore
if "%choice%"=="8"  goto generate
if "%choice%"=="9"  goto agentrun
if "%choice%"=="10" goto analyze
if "%choice%"=="11" goto automap
if "%choice%"=="12" goto watch
if "%choice%"=="13" goto jiratest
if "%choice%"=="14" goto status
if "%choice%"=="15" goto codereview
if "%choice%"=="16" goto autofix
if "%choice%"=="17" goto optimize
if "%choice%"=="18" goto swarmpipeline
goto fullsuite

:: ─────────────────────────────────────────────────────────────────
::  TEST RUNNER
:: ─────────────────────────────────────────────────────────────────

:fullsuite
cls
echo.
echo  %GREEN%▶  Running: Full Test Suite%RESET%
echo  %GRAY%  All 22 test sections · results saved to test_run_log.txt%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_full_suite.py
goto end

:payment
cls
echo.
echo  %GREEN%▶  Running: Payment Methods%RESET%
echo  %GRAY%  Cash · Credit Card · Quick Cash · Gift Card%RESET%
echo  %YELLOW%  NOTE: fill in card details in test_payment_methods.py before Credit Card.%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python -c "import uiautomator2 as u2; from tests.generated import test_payment_methods; d=u2.connect('af8e6020'); test_payment_methods.run(d, print)"
goto end

:attendance
cls
echo.
echo  %GREEN%▶  Running: Attendance Clock%RESET%
echo  %GRAY%  Clock in / clock out — 7-scroll rule applied%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python -c "import uiautomator2 as u2; from tests.generated import test_attendance_clock; d=u2.connect('af8e6020'); test_attendance_clock.run(d, print)"
goto end

:nova55f
cls
echo.
echo  %GREEN%▶  Nova 55F — Choose a test flow:%RESET%
echo.
echo   %GREEN%a%RESET%  Purchase Flow       %GRAY%full end-to-end purchase%RESET%
echo   %GREEN%b%RESET%  Refund Flow         %GRAY%refund a completed transaction%RESET%
echo   %GREEN%c%RESET%  Trading Day         %GRAY%open + close trading day%RESET%
echo   %GREEN%d%RESET%  Reports             %GRAY%X report · Z report · Product report%RESET%
echo   %GREEN%e%RESET%  Drawer Navigation   %GRAY%all hamburger menu items%RESET%
echo   %GREEN%f%RESET%  Catalog Management  %GRAY%add · edit · remove items%RESET%
echo   %GREEN%g%RESET%  Assign Customer     %GRAY%link customer to transaction%RESET%
echo   %GREEN%h%RESET%  ALL Nova Flows      %GRAY%run all flows in sequence%RESET%
echo.
set /p "nova_choice=  Choice: "
if "%nova_choice%"=="a" python -c "import uiautomator2 as u2; from tests.generated import test_process_purchase; d=u2.connect('af8e6020'); test_process_purchase.run(d, print)"
if "%nova_choice%"=="b" python -c "import uiautomator2 as u2; from tests.generated import test_refund; d=u2.connect('af8e6020'); test_refund.run(d, print)"
if "%nova_choice%"=="c" python -c "import uiautomator2 as u2; from tests.generated import test_trading_day; d=u2.connect('af8e6020'); test_trading_day.run(d, print)"
if "%nova_choice%"=="d" python -c "import uiautomator2 as u2; from tests.generated import test_x_report, test_z_report, test_product_report; d=u2.connect('af8e6020'); test_x_report.run(d,print); test_z_report.run(d,print); test_product_report.run(d,print)"
if "%nova_choice%"=="e" python -c "import uiautomator2 as u2; from tests.generated import test_drawer_navigation; d=u2.connect('af8e6020'); test_drawer_navigation.run(d, print)"
if "%nova_choice%"=="f" python -c "import uiautomator2 as u2; from tests.generated import test_catalog_management; d=u2.connect('af8e6020'); test_catalog_management.run(d, print)"
if "%nova_choice%"=="g" python -c "import uiautomator2 as u2; from tests.generated import test_assign_customer; d=u2.connect('af8e6020'); test_assign_customer.run(d, print)"
if "%nova_choice%"=="h" goto fullsuite
goto end

:: ─────────────────────────────────────────────────────────────────
::  AI AGENTS
:: ─────────────────────────────────────────────────────────────────

:smart
cls
echo.
echo  %CYAN%🧠  Running: Smart Run%RESET%
echo  %GRAY%  Tests + auto-analysis + auto-fix — uses Agent 3 + 4%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --smart
goto end

:full
cls
echo.
echo  %CYAN%🧠  Running: Full Pipeline%RESET%
echo  %GRAY%  All 4 agents in sequence: Explore → Generate → Run → Analyze%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --all
goto end

:explore
cls
echo.
echo  %CYAN%🗺️   Running: Flow Explorer — Agent 1%RESET%
echo  %GRAY%  Maps every screen and button · outputs app_map.json%RESET%
echo  %YELLOW%  Est. cost: $2–5 (Opus vision)%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --explore
goto end

:generate
cls
echo.
echo  %CYAN%✍️   Running: Test Generator — Agent 2%RESET%
echo  %GRAY%  Reads app_map.json · writes 20+ test files%RESET%
echo  %YELLOW%  Est. cost: $3–7 (Sonnet)%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --generate
goto end

:agentrun
cls
echo.
echo  %CYAN%🧠  Running: AI-Driven Test Runner — Agent 3%RESET%
echo  %GRAY%  Decides what to skip, retry, or abort based on live state%RESET%
echo  %YELLOW%  Est. cost: $5–15 (Sonnet)%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --run
goto end

:analyze
cls
echo.
echo  %CYAN%🔍  Running: Failure Analyst — Agent 4%RESET%
echo  %GRAY%  Diagnoses last run · batches identical errors · applies fixes%RESET%
echo  %YELLOW%  Est. cost: $1–5 (Opus, batched)%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --analyze
goto end

:: ─────────────────────────────────────────────────────────────────
::  DEVICE MAPPER
:: ─────────────────────────────────────────────────────────────────

:automap
cls
echo.
echo  %YELLOW%📸  Running: Auto-Map Mode%RESET%
echo  %GRAY%  AI navigates the app · screenshots every screen · builds full map%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\device_mapper"
python main.py
goto end

:watch
cls
echo.
echo  %YELLOW%👁️   Running: Watch Mode (passive recorder)%RESET%
echo  %GRAY%  Navigate the app yourself — this silently records every screen%RESET%
echo  %GRAY%  Press Ctrl+C when done%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\device_mapper"
python watch.py
goto end

:: ─────────────────────────────────────────────────────────────────
::  QA AGENT — Jira to Tests
:: ─────────────────────────────────────────────────────────────────

:jiratest
cls
echo.
echo  %YELLOW%🎫  Running: Jira Ticket → Test File%RESET%
echo  %GRAY%  Paste your Jira ticket when prompted · get a ready-to-run test%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\qa_agent"
python run_agent.py
goto end

:: ─────────────────────────────────────────────────────────────────
::  STATUS
:: ─────────────────────────────────────────────────────────────────

:status
cls
echo.
echo  %WHITE%📊  Checking Status..%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
python run_agents.py --status
goto end

:: ─────────────────────────────────────────────────────────────────
::  RUFLO AI SWARM
:: ─────────────────────────────────────────────────────────────────

:codereview
cls
echo.
echo  %MAGENTA%⚡  Ruflo: Code Review%RESET%
echo  %GRAY%  Scanning all tests against 8 hard-won rules:%RESET%
echo  %GRAY%  scroll(7) · attendance screen order · ECR tab · no-modifier items%RESET%
echo  %GRAY%  payment resource IDs · no child_count · dismiss alias · Hebrew fallbacks%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
npx claude-flow@alpha sparc run "You are reviewing the Nayax POS test suite. Check every .py file in the tests/ and tests/generated/ folders for these exact rules: RULE 1 - Scroll to find Attendance Clock must use 7 iterations with coordinate swipe(360,550,360,350), not swipe_ext and not 3 iterations. RULE 2 - After opening Attendance Clock, never assert Clock In exists immediately - check for employee list or PIN screen first using resourceId ecr:id/PhoneScreen.EmployeeList. RULE 3 - ECR management must only be accessed from the Tables tab hamburger, never from the Catalog tab hamburger. RULE 4 - When adding items to cart, never tap the first item blindly (it may be Extra Large Pizza with modifier) - always try Pasta, Salad, or Medium Pizza first. RULE 5 - Payment method buttons must use resource IDs: Cash=ecr:id/PaymentScreen.MethodsList.Cash, CreditCard=ecr:id/PaymentScreen.MethodsList.CreditCard, QuickCash=ecr:id/PaymentScreen.MethodsList.QuickCash, GiftCard=ecr:id/PaymentScreen.MethodsList.StoreVoucher. RULE 6 - Never use .child_count - use .exists or .count instead. RULE 7 - In transaction_tests.py, the line _dismiss_exit_dialog = _dismiss_any_dialog must exist right after the _dismiss_any_dialog function. RULE 8 - All device(text=...) checks need Hebrew fallbacks, e.g. device(text='Cash').exists or device(text='מזומן').exists. List every file and line number that violates any rule."
goto end

:autofix
cls
echo.
echo  %MAGENTA%⚡  Ruflo: Auto-Fix Failures%RESET%
echo  %GRAY%  Swarm reads FAILED_TESTS.py · fixes every broken test%RESET%
echo  %GRAY%  5 agents working in parallel — may take a few minutes%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
npx claude-flow@alpha swarm "Read the file FAILED_TESTS.py in the current directory. For every test marked as NEEDS MANUAL FIX, INVESTIGATE, or BROKEN, open its source file and fix the problem. Apply these rules when fixing: use 7-iteration coordinate swipe for Attendance Clock, check for employee list screen before Clock In button, always use no-modifier items (Pasta/Salad/Medium Pizza) when adding items to cart, use resource IDs for payment buttons, add Hebrew fallbacks to all text checks, ensure _dismiss_exit_dialog alias exists in transaction_tests.py. After fixing each file, save it. Print a summary of every fix made." --agents 5
goto end

:optimize
cls
echo.
echo  %MAGENTA%⚡  Ruflo: Test Optimizer%RESET%
echo  %GRAY%  Finding slow · flaky · duplicate tests — report only, no changes%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
npx claude-flow@alpha sparc run "Analyze all Python test files in the tests/ and tests/generated/ folders. Find: 1) Tests with too many time.sleep() calls that could be made faster. 2) Tests that test the same thing as another test (duplicates). 3) Tests that rely on text matching without resource ID fallback (fragile). 4) Tests with hardcoded waits longer than 3 seconds. 5) Any test missing a proper cleanup step that could leave the app in a broken state for the next test. For each issue found, explain the problem and suggest the fix in plain English. Do not change any files — just report."
goto end

:swarmpipeline
cls
echo.
echo  %MAGENTA%⚡  Ruflo: Swarm Pipeline%RESET%
echo  %GRAY%  5 agents running full pipeline in parallel — maximum power%RESET%
echo  %YELLOW%  Est. cost: $15–30 · use when you need everything fresh%RESET%
echo.
cd /d "C:\Users\Edan\OneDrive\Desktop\Official test\edans automation test 1"
npx claude-flow@alpha swarm "Run the full Nayax QA pipeline in parallel: Agent 1 - read agent_output/app_map.json and check if it needs updating. Agent 2 - check tests/generated/ for any missing test files based on the app map. Agent 3 - read agent_output/failure_analysis_report.json and summarize the latest failures. Agent 4 - check all test files for violations of the 8 test pattern rules (scroll iterations, attendance screen, ECR tab, item modifiers, payment resource IDs, child_count, dismiss alias, Hebrew fallbacks). Agent 5 - generate a status report summarizing what is passing, what is failing, and what needs attention next. Save the combined report to agent_output/swarm_report.txt" --agents 5
goto end

:end
echo.
echo  %GRAY%────────────────────────────────────────────────────────────────%RESET%
echo  %GREEN%  Done.%RESET%  %GRAY%Press any key to return to the menu or close this window.%RESET%
pause >nul
goto menu
