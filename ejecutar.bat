@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (
  py -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
  goto :eof
)
where python >nul 2>&1
if %errorlevel%==0 (
  python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
  goto :eof
)
where uv >nul 2>&1
if %errorlevel%==0 (
  uv run python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
  goto :eof
)
echo No se encontro Python, py ni uv en PATH.
pause
