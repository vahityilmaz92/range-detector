@echo off
rem Elle kontrol: derleme + birim testleri
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv bulunamadi. Once START_WINDOWS.cmd calistirin.
  exit /b 1
)
".venv\Scripts\python.exe" -m unittest discover -s tests -q
if errorlevel 1 (
  echo TESTLER BASARISIZ.
  exit /b 1
)
echo Testler tamam.
