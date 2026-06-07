@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo ============================================
echo    Demarrage ESTIA - Station A
echo ============================================

echo.
echo [1/3] Demarrage Odoo Docker...
docker compose up -d
if errorlevel 1 (
    echo [WARN] docker compose a echoue - verifiez Docker Desktop.
)
timeout /t 5 /nobreak >nul

echo.
echo [2/3] Demarrage Backend FastAPI...
start "ESTIA Backend" cmd /k "set PYTHONUTF8=1 && python -m uvicorn api.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul

echo.
echo [3/3] Demarrage Frontend Vite...
start "ESTIA Frontend" cmd /k "cd frontend && npm run dev"
timeout /t 3 /nobreak >nul

echo.
echo ============================================
echo    ESTIA est pret !
echo ============================================
echo    Frontend  : http://localhost:5173
echo    Backend   : http://127.0.0.1:8000
echo    API docs  : http://127.0.0.1:8000/docs
echo    Dashboard : http://localhost:5173/dashboard
echo    Odoo CRM  : http://localhost:8069  (admin / admin)
echo ============================================
pause
endlocal
