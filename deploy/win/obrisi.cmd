@echo off
chcp 65001 >nul
echo Ovo uklanja vrhsudrs iz Claude Desktop-a.
echo Folder i baza ostaju, njih obrisi rucno:
echo   %~dp0
echo.
choice /c DN /m "Nastavi (D=da, N=ne)"
if errorlevel 2 exit /b 0
set "PYTHONUTF8=1"
"%~dp0python\python.exe" "%~dp0uninstall.py"
