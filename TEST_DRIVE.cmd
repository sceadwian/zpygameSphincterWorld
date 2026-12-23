@echo off
pushd "%~dp0"
".venv\Scripts\python.exe" -c "from sphincter.game import run; run(test_drive=True)"
if errorlevel 1 pause
popd
