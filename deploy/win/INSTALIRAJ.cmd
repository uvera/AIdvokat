@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
"%~dp0python\python.exe" "%~dp0install.py"
if errorlevel 1 exit /b 1

rem Read the big files through once. Windows Defender scans every new file on
rem first access, and the baza plus vector matrix are over a gigabyte; paying
rem that here means the first search in Claude is not the one that waits.
echo.
echo Priprema baze za prvi upit (jednom, moze da potraje minut)...
if exist "%~dp0data\vrhsudrs.db" type "%~dp0data\vrhsudrs.db" >nul 2>&1
if exist "%~dp0data\vectors.i8" type "%~dp0data\vectors.i8" >nul 2>&1
if exist "%~dp0data\model\model.onnx" type "%~dp0data\model\model.onnx" >nul 2>&1
echo Gotovo.
