@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "MODE=%~1"
if "%MODE%"=="" set "MODE=toggle"

powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%scripts\janadhikar-control.ps1" -Mode "%MODE%"

if "%~1"=="" (
  echo.
  echo Tip: Run again anytime to toggle ON/OFF, or pass "on", "off", or "status".
  pause
)
