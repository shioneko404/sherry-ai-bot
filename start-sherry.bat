@echo off
chcp 65001 >nul
REM 雪莉啟動檔（Windows）
cd /d "%~dp0"
uv run main.py
echo.
echo 雪莉已經停止了。按任意鍵關閉這個視窗。
pause >nul
