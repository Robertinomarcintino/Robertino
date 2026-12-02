@echo off
setlocal
title full export
cd /d "%~dp0"
echo ============================================================
echo  MT5 data export  -  full export
echo ============================================================
echo.
set "PYCMD="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYCMD=py -3"
if not defined PYCMD (
  python --version >nul 2>&1
  if not errorlevel 1 set "PYCMD=python"
)
if not defined PYCMD (
  echo Python was not found on this PC.
  echo Please install Python 3 from https://www.python.org/downloads/
  echo ^(tick "Add python.exe to PATH" in the installer^), then run this file again.
  echo.
  pause
  exit /b 1
)
echo Using: %PYCMD%
echo Installing / updating the needed packages ^(MetaTrader5, numpy^) ...
%PYCMD% -m pip install --upgrade MetaTrader5 numpy
if errorlevel 1 (
  echo.
  echo WARNING: the package installation reported a problem. Trying to continue anyway.
)
echo.
%PYCMD% export_all.py %*
set "RC=%errorlevel%"
echo.
echo ------------------------------------------------------------
echo  Finished ^(exit code %RC%^). Read the messages above.
echo  If it stopped, just double-click this file again: it continues where it stopped.
echo ------------------------------------------------------------
pause
endlocal
