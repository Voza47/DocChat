@echo off
setlocal
cd /d "%~dp0.."

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at venv\Scripts\python.exe
    echo Run: python -m venv venv ^&^& venv\Scripts\pip install -r backend\requirements.txt
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies not found.
    echo Run: cd frontend ^&^& npm install
    exit /b 1
)

echo Starting DocChat Backend on http://127.0.0.1:8000 ...
start "DocChat Backend" cmd /k "cd /d "%~dp0.." && venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000"

echo Starting DocChat Frontend on http://localhost:5173 ...
start "DocChat Frontend" cmd /k "cd /d "%~dp0..\frontend" && npm run dev"

echo.
echo DocChat is starting!
echo   Frontend: http://localhost:5173
echo   Backend:  http://127.0.0.1:8000/docs
echo.
