@echo off
REM Opens the PharmaPilot screen on this laptop only (http://localhost:8501).
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First time: python -m venv .venv  then  .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m streamlit run local_screen\main.py
