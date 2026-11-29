@echo off
setlocal
cd /d "%~dp0"
title ShopKart launcher

echo ==============================================
echo   ShopKart - local setup and start (SQLite)
echo ==============================================

rem ---- Find Python 3.10 - 3.13 (prebuilt packages are not available for newer versions yet) ----
set "PY="
for %%V in (3.12 3.13 3.11 3.10) do if not defined PY (
  py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
)
if not defined PY (
  python -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo.
  echo [ERROR] Python 3.10 - 3.13 was not found. Install Python 3.12 from
  echo         https://www.python.org/downloads/  ^(tick "Add python.exe to PATH"^) and run this again.
  pause
  exit /b 1
)

rem ---- Check Node.js 18+ ----
node -e "process.exit(+process.versions.node.split('.')[0] >= 18 ? 0 : 1)" >nul 2>nul
if errorlevel 1 (
  echo.
  echo [ERROR] Node.js 18 or newer was not found. Install the LTS version from https://nodejs.org/ and run this again.
  pause
  exit /b 1
)

rem ---- Backend: virtual environment + packages (first run, or if a copied .venv does not work here) ----
backend\.venv\Scripts\python.exe -c "import fastapi, uvicorn, sqlalchemy, bcrypt" >nul 2>nul
if errorlevel 1 (
  echo.
  echo [1/3] Setting up the Python environment ^(first run only^)...
  if exist backend\.venv rmdir /s /q backend\.venv
  %PY% -m venv backend\.venv
  if errorlevel 1 ( echo [ERROR] Could not create the virtual environment. & pause & exit /b 1 )
  backend\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r backend\requirements.txt
  if errorlevel 1 ( echo [ERROR] Installing Python packages failed. Check your internet connection. & pause & exit /b 1 )
)

rem ---- Database: SQLite file backend\ecommerce.db, created with demo data if missing ----
if not exist backend\ecommerce.db (
  echo.
  echo [2/3] Creating the SQLite database with demo data...
  pushd backend
  .venv\Scripts\python.exe -m app.seed
  popd
)

rem ---- Frontend packages ----
if not exist frontend\node_modules\.bin\vite.cmd (
  echo.
  echo [3/3] Installing frontend packages ^(first run only^)...
  pushd frontend
  call npm install --no-fund --no-audit
  if errorlevel 1 ( popd & echo [ERROR] npm install failed. Check your internet connection. & pause & exit /b 1 )
  popd
)

rem ---- Start both servers in their own windows ----
echo.
echo Starting backend  on http://localhost:8000 ...
start "ShopKart backend (close to stop)" /D "%~dp0backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
echo Starting frontend on http://localhost:5173 ...
start "ShopKart frontend (close to stop)" /D "%~dp0frontend" cmd /k "npm run dev"

timeout /t 6 /nobreak >nul
start "" http://localhost:5173

echo.
echo ShopKart is running:  http://localhost:5173
echo Admin console:        http://localhost:5173/admin/login
echo.
echo Demo logins (password for all: Password@123)
echo   customer@demo.com   seller@demo.com   admin@demo.com
echo.
echo To stop, close the two server windows.
pause
