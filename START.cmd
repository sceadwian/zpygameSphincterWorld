@echo off
setlocal
set "SW_ROOT=%~dp0"
if not exist "%SW_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%SW_ROOT%"
"%SW_ROOT%.venv\Scripts\python.exe" "%SW_ROOT%zpySphincterTestGround.py" %*
set "SW_EXIT=%ERRORLEVEL%"
popd
if "%SW_EXIT%"=="0" exit /b 0
echo.
echo Sphincter World could not start or stopped with an error.
echo Please copy the error text above when reporting the problem.
pause
exit /b %SW_EXIT%

:missing_environment
echo The project Python environment was not found:
echo "%SW_ROOT%.venv\Scripts\python.exe"
echo It needs Python 3.11 with pygame 2.6.1 (see requirements.txt).
pause
exit /b 1
