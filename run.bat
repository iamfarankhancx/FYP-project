@echo off
title AI-Generated Image and Deepfake Detection System - FYP
echo ====================================================================
echo   AI-Generated Image ^& Deepfake Detection System (Final Year Project)
echo ====================================================================
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)
echo Starting Flask Server at http://127.0.0.1:5000 ...
.venv\Scripts\python.exe app.py
pause
