@echo off
echo Installing Flower Shop Website Dependencies...
echo.

REM Create virtual environment
python -m venv venv

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install dependencies
pip install -r requirements.txt

echo.
echo Installation completed!
echo To run the application, execute: run_server.bat
pause