@echo off
echo Starting Wedding Hall Management System...

if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Running install.bat first...
    call install.bat
)

streamlit run app.py

pause
