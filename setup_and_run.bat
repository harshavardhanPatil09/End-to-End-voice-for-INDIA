@echo off
echo ==========================================================
echo    Antigravity Voice Prototype Setup
echo ==========================================================

echo [1/3] Creating Python Virtual Environment (venv)...
python -m venv venv

echo [2/3] Activating Virtual Environment...
call venv\Scripts\activate.bat

echo [3/3] Installing Dependencies...
pip install -r requirements.txt

echo.
echo ==========================================================
echo    Setup Complete!
echo ==========================================================
echo To start the Antigravity voice prototype, ensure your Ollama
echo is running with the proper model (e.g., "ollama run qwen"), then run:
echo.
echo     venv\Scripts\activate
echo     python main.py
echo ==========================================================
pause
