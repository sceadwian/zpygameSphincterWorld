@echo off
pushd "%~dp0"
".venv\Scripts\python.exe" -c "from sphincter.game import run; run(create_crew=True)"
if errorlevel 1 pause
popd
