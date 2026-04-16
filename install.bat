@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if errorlevel 1 (
  echo.
  echo Installation failed. See the PowerShell error output above.
  pause
  exit /b 1
)
echo.
echo Installation finished. Restart Codex when convenient.
pause
