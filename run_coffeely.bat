@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo Virtual environment belum dibuat. Jalankan langkah instalasi pada README.md.
  pause
  exit /b
)
venv\Scripts\python.exe app.py
pause
