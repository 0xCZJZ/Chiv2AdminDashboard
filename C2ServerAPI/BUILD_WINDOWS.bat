@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\\Scripts\\python.exe" (
    echo [ERREUR] Environnement .venv introuvable.
    echo Cree-le avec : py -3.15 -m venv .venv
    pause
    exit /b 1
)

call ".venv\\Scripts\\activate.bat"
python -m pip install --upgrade pip setuptools wheel
python -m pip install --upgrade "PyInstaller>=6.22.3" PyQt5 pyperclip pywin32 discord.py gspread cryptography pyinstaller-versionfile pip-licenses

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

python -m PyInstaller --clean --noconfirm Chiv2AdminDashboard.spec
if errorlevel 1 (
    echo.
    echo [ECHEC] La compilation a echoue.
    pause
    exit /b 1
)

echo.
echo [OK] EXE cree : dist\\Chiv2AdminDashboard.exe
pause
