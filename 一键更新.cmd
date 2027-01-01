@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul 2>nul
title Warframe Data Board - Update
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0update.ps1"
if errorlevel 1 (
  echo.
  echo [FAILED] Update did not finish - see the messages above.
) else (
  echo.
  echo [DONE] The board html has been regenerated.
)
echo.
pause