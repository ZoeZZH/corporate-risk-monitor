@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
set "PYTHONIOENCODING=utf-8"

echo ============================================
echo  舆情监控小程序 - 本地启动
echo ============================================
echo.
echo 提示：没有 API Key 也能启动。
echo 在页面中勾选「演示模式」即可体验完整预置案例；演示模式不会联网、不写数据库。
echo.

%PY% -c "import streamlit, pandas, plotly, openpyxl, httpx, pydantic" >nul 2>nul
if errorlevel 1 (
    echo 缺少依赖，请先运行：
    echo   %PY% -m pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

start "" http://localhost:8501
%PY% -m streamlit run app.py
pause
