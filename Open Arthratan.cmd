@echo off
setlocal
title Arthratan Mythology - local preview
set "PYTHON=%LocalAppData%\Programs\Thonny\python.exe"
if not exist "%PYTHON%" set "PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" -S -B "%~dp0scripts\preview.py"
if errorlevel 1 pause
