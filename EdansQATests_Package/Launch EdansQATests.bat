@echo off
cd /d "%~dp0"
set PATH=%~dp0adb;%PATH%
start "" "%~dp0EdansQATests.exe"
