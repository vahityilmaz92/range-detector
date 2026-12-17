@echo off
rem Gelistirme kopyasi: orijinal panel (8501) ile cakismamak icin 8502 portunda acar.
setlocal
set "RANGE_DETECTOR_PORT=8502"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0START_WINDOWS.ps1"
if errorlevel 1 pause
