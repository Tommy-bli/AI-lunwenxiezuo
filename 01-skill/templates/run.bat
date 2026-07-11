@echo off
cd /d "%~dp0"
echo ====================================
echo   AI 论文写作助手
echo ====================================
echo.
echo 启动 Streamlit 服务...
echo.

REM 检查 .env 是否存在
if not exist ".env" (
    echo [!] 未找到 .env 文件
    echo     请复制 .env.example 为 .env 并填入 DEEPSEEK_API_KEY
    echo.
    pause
    exit /b 1
)

streamlit run app.py --server.port 8501
