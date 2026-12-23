@echo off
pushd "%~dp0"
".venv\Scripts\python.exe" -c "from sphincter.game import run; run(home_demo='industry')"
if errorlevel 1 pause
popd
