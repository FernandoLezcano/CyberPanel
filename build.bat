@echo off
REM build.bat — Compiles CyberPanel into a single .exe using PyInstaller.
REM Run this script from the CyberPanel project folder.

echo.
echo  Installing dependencies...
pip install psutil pyinstaller --quiet

echo.
echo  Building CyberPanel.exe...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name CyberPanel ^
    --hidden-import psutil ^
    main.py

echo.
if exist dist\CyberPanel.exe (
    echo  SUCCESS: dist\CyberPanel.exe is ready.
    echo  You can copy it anywhere — no Python installation needed.
) else (
    echo  BUILD FAILED — check the output above for errors.
)
echo.
pause
