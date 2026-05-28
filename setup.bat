@echo off
echo Creating virtual environment...
py -3.12 -m venv venv
call venv\Scripts\activate.bat
echo Upgrading pip...
pip install --upgrade pip
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Setup complete!
echo To run: venv\Scripts\activate  then  python main.py
