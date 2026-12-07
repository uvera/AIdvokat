@echo off
set "VRHSUDRS_HOME=%~dp0"
set "VRHSUDRS_DATA=%VRHSUDRS_HOME%data"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
"%VRHSUDRS_HOME%python\python.exe" -m vrhsudrs.cli %*
