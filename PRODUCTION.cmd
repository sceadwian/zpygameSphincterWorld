@echo off
pushd "%~dp0"
".venv\Scripts\python.exe" -c "from sphincter.game import run; run(home_demo='fire')"
if errorlevel 1 pause
popd
