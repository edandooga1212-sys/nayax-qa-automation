@echo off
chcp 65001 >nul
title Nayax POS — Official QA Run
color 0A
cd /d "C:\Users\Edan\Desktop\edans automation test 1"

echo.
echo ============================================================
echo    Nayax POS — Official QA Test Run
echo ============================================================
echo.
echo  Watch your device — tests are starting now...
echo.

python -u run_tests_cli.py 2>&1 | tee test_run_log.txt

echo.
echo ============================================================
echo  Done! Full log saved to: test_run_log.txt
echo ============================================================
echo.
pause
