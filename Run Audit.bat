@echo off
title LASS Active Engine
cd /d C:\LASS
echo Launching Local Adaptive System Scan Framework...
call .venv\Scripts\activate
python lass_core.py
pause
