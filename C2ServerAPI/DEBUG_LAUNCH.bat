@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\\Chiv2AdminDashboard.exe" (
  echo EXE introuvable : dist\\Chiv2AdminDashboard.exe
  pause
  exit /b 1
)
start "" "dist\\Chiv2AdminDashboard.exe" --skip-update --no-wait
echo Application lancee sans auto-update ni attente de Chivalry 2.
echo Journal de diagnostic :
echo %%LOCALAPPDATA%%\\Chiv2AdminDashboard\\startup.log
pause
