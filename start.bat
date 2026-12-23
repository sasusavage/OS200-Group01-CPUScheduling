@echo off
rem Windows: double-click this file to start the simulator.
rem It opens http://127.0.0.1:5050 in your browser. Close this window to stop it.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First run: setting up Python and Flask ^(needs internet once^)...
  py -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install -q -r requirements.txt
)
start "" http://127.0.0.1:5050
.venv\Scripts\python app.py
pause
