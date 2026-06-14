@echo off
setlocal

:: Garantir que System32 est dans le PATH
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"

:: Stocker le repertoire racine dans une variable (evite les problemes de guillemets)
set "ROOTDIR=%~dp0"
set "FRONTDIR=%~dp0frontend"

cd /d "%ROOTDIR%"

echo ============================================
echo    Demarrage ESTIA - Station A
echo ============================================

echo.
echo [1/3] Demarrage Odoo Docker...
docker compose up -d
if errorlevel 1 (
    echo [WARN] docker compose a echoue - verifiez Docker Desktop.
)
ping -n 6 127.0.0.1 >nul

echo.
echo [2/3] Demarrage Backend FastAPI (port 8000)...
start "ESTIA Backend" cmd /k "cd /d %ROOTDIR% && python -m uvicorn api.main:app --host 127.0.0.1 --port 8000"
ping -n 4 127.0.0.1 >nul

echo.
echo [3/3] Demarrage Frontend Vite (port 5173)...
start "ESTIA Frontend" cmd /k "cd /d %FRONTDIR% && npm run dev"
ping -n 4 127.0.0.1 >nul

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
