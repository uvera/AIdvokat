@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
"%~dp0python\python.exe" "%~dp0install.py"
