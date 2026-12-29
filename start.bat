@echo off
title CareerSync AI Launcher
echo Starting CareerSync AI Backend (http://127.0.0.1:8000)...
start "CareerSync Backend" cmd /k "cd /d ""%~dp0backend"" && if not exist .env copy .env.example .env >nul && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

timeout /t 2 /nobreak >nul

echo Starting CareerSync AI Frontend (http://localhost:5173)...
start "CareerSync Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev -- --host 127.0.0.1 --port 5173"

timeout /t 3 /nobreak >nul
start http://localhost:5173
echo.
echo CareerSync AI is starting!
echo   Frontend: http://localhost:5173
echo   Backend:  http://127.0.0.1:8000/docs
echo Close the two opened terminal windows to stop the servers.
